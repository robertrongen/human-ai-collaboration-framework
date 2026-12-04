"""Pinned CommonMark parsing, table support and revision-aware safe references."""
import html
from importlib.metadata import PackageNotFoundError, version
import posixpath
import re
from urllib.parse import quote, unquote, urlsplit

from publication_common import Invalid, require, safe_path

DEPENDENCIES = {"markdown-it-py": "4.3.0", "mdurl": "0.1.2"}
FORMAT = "publication-v2+markdown-it-py-4.3.0+mdurl-0.1.2"
PROVENANCE_FORMAT = FORMAT + "+provenance-v1"
CSP = "default-src 'none'; base-uri 'none'; form-action 'none'"


def parser():
    try:
        for name, pinned in DEPENDENCIES.items():
            require(version(name) == pinned, f"Install pinned publication/requirements.txt: {name}=={pinned}")
        from markdown_it import MarkdownIt
    except (ImportError, PackageNotFoundError) as exc:
        raise Invalid("Install publication/requirements.txt in the build environment") from exc
    md = MarkdownIt("commonmark", {"html": False, "typographer": False, "linkify": False}).enable("table")
    # Recognize unsafe destinations so our stricter resolver can report them and
    # remove their link tokens. Nothing is rendered before this filtering step.
    md.validateLink = lambda url: True
    md.normalizeLink = lambda url: url
    return md


def plain(tokens):
    return "".join(plain(t.children) if t.children else t.content
                   for t in tokens if t.type not in ("html_inline",))


def heading_ids(tokens):
    used, result = set(), []
    for i, token in enumerate(tokens):
        if token.type == "heading_open":
            text = plain(tokens[i+1].children or []).lower()
            base = re.sub(r"[^\w\- ]", "", text).replace(" ", "-")
            value, suffix = base, 0
            while value in used:
                suffix += 1
                value = f"{base}-{suffix}"
            used.add(value)
            result.append(value)
            token.attrSet("id", value)
    return result


def headings(text):
    return heading_ids(parser().parse(text))


def page(body, title="Local framework retrieval candidate", *, images=False, stylesheet=None,
         search_metadata=None):
    policy = CSP
    head = ""
    if images:
        policy += "; img-src 'self'"
    if stylesheet:
        policy += "; style-src 'self'"
        head = ('<meta name="viewport" content="width=device-width, initial-scale=1">'
                '<link rel="stylesheet" href="' + html.escape(stylesheet, quote=True) + '">')
    if search_metadata is not None:
        title, description, canonical = search_metadata
        head += ('<meta name="description" content="' + html.escape(description, quote=True) + '">'
                 '<link rel="canonical" href="' + html.escape(canonical, quote=True) + '">')
    return ('<!doctype html>\n<html lang="en"><head><meta charset="utf-8">'
            '<meta http-equiv="Content-Security-Policy" content="' + html.escape(policy, quote=True) +
            '">' + head + '<title>' + html.escape(title) + '</title></head><body>' + body + '</body></html>\n').encode()


class References:
    def __init__(self, path, documents, read_source, repository, sha):
        self.path, self.documents = path, documents
        self.read_source, self.repository, self.sha = read_source, repository, sha
        self.issues = []
        self.cache = dict(documents)
        self.fragments = {}

    def issue(self, target, reason):
        self.issues.append({"document": self.path, "target": target, "reason": reason})
        return None, False

    def resolve(self, target):
        try:
            require(isinstance(target, str) and not any(ord(c) < 33 or ord(c) == 127 for c in target), "Whitespace/control in URL")
            require("\\" not in target and not re.search(r"%(?![0-9a-fA-F]{2})", target), "Malformed URL encoding")
            parsed = urlsplit(target)
            if parsed.scheme:
                require(parsed.scheme.lower() in ("https", "http", "mailto"), "Unsafe scheme")
                if parsed.scheme.lower() in ("https", "http"):
                    require(bool(parsed.netloc) and bool(parsed.hostname), "Missing host")
                    parsed.port  # reject malformed/out-of-range ports
                else:
                    require(bool(parsed.path) and not parsed.netloc, "Malformed mailto URL")
                return quote(target, safe=":/?#[]@!$&'()*+,;=%-._~"), False
            require(not parsed.netloc and not target.startswith("/"), "Absolute/protocol-relative URL")
            decoded = unquote(parsed.path, errors="strict")
            require("\\" not in decoded and not decoded.startswith("/"), "Unsafe encoded path")
            dest = posixpath.normpath(posixpath.join(posixpath.dirname(self.path), decoded)) if decoded else self.path
            safe_path(dest)  # rejects normalized traversal above the repository root
        except (ValueError, UnicodeError):
            return self.issue(target, "unsafe-url")
        if dest not in self.cache:
            try:
                require(self.read_source is not None, "No Git source resolver")
                self.cache[dest] = self.read_source(dest)
            except Invalid:
                return self.issue(target, "missing-or-unsafe-target")
        if parsed.fragment:
            if dest not in self.fragments:
                try:
                    self.fragments[dest] = headings(self.cache[dest].decode("utf-8")) if dest.endswith(".md") else []
                except UnicodeError:
                    self.fragments[dest] = []
            if unquote(parsed.fragment) not in self.fragments[dest]:
                return self.issue(target, "missing-fragment")
        github = dest not in self.documents
        if github:
            require(self.repository is not None and self.sha is not None, "Missing exact GitHub revision context")
            require(re.fullmatch(r"[0-9a-f]{40}", self.sha), "Expected full source SHA")
            require(re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", self.repository) and
                    all(p not in (".", "..") for p in self.repository.split("/")), "Unsafe repository identifier")
            href = f"https://github.com/{self.repository}/blob/{self.sha}/{quote(dest, safe='/')}"
        else:
            local = dest[:-3] + ".html" if dest.endswith(".md") else dest
            href = posixpath.relpath(local, posixpath.dirname(self.path) or ".")
        if parsed.query:
            href += "?" + quote(parsed.query, safe="=&;%+,-._~")
        if parsed.fragment:
            href += "#" + quote(unquote(parsed.fragment), safe="-._~")
        return href, github


def render(raw, path, documents, read_source=None, repository=None, sha=None,
           publication_type="local-candidate", *, inline_images=(), stylesheet=None, search_metadata=None):
    require(publication_type in ("local-candidate", "synthetic-test", "production-candidate",
                                 "synthetic-production-candidate"), "Unknown candidate semantics")
    md = parser()
    from markdown_it.token import Token
    tokens = md.parse(raw.decode("utf-8"))
    heading_ids(tokens)
    refs = References(path, documents, read_source, repository, sha)

    def text_token(value):
        token = Token("text", "", 0)
        token.content = value
        return token

    def filter_inline(children):
        result, links = [], []
        for token in children:
            if token.type == "link_open":
                href, github = refs.resolve(token.attrGet("href"))
                links.append((href, github))
                if href is not None:
                    token.attrs = {"href": href}
                    if github:
                        token.attrSet("data-reference", "github")
                        token.attrSet("title", f"GitHub source at {sha}")
                    result.append(token)
            elif token.type == "link_close":
                href, github = links.pop()
                if href is not None:
                    if github:
                        result.append(text_token(f" [GitHub @ {sha[:12]}]"))
                    result.append(token)
            elif token.type == "image":
                src = token.attrGet("src")
                if src in inline_images:
                    token.attrs = {"src": src, "alt": ""}
                    result.append(token)
                    continue
                # Preserve other image descriptions and references as links.
                label = "Image: " + plain(token.children or [])
                href, github = refs.resolve(src)
                if href:
                    opening = Token("link_open", "a", 1)
                    opening.attrSet("href", href)
                    if github:
                        opening.attrSet("data-reference", "github")
                        label += f" [GitHub @ {sha[:12]}]"
                    result.extend([opening, text_token(label), Token("link_close", "a", -1)])
                else:
                    result.append(text_token(label))
            else:
                result.append(token)
        return result

    for token in tokens:
        if token.type == "inline":
            token.children = filter_inline(token.children or [])
        elif token.type == "fence":
            token.info = ""  # no highlighter, plugins, styles or generated class names
        if token.attrGet("style") is not None:
            # Table alignment is presentation metadata, not arbitrary CSS.
            style = token.attrs.pop("style")
            match = re.fullmatch(r"text-align:(left|right|center)", style)
            require(match is not None, "Unexpected parser style attribute")
            token.attrSet("align", match[1])
    title = "Local framework retrieval candidate"
    if publication_type == "production-candidate":
        require(isinstance(repository, str) and
                re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository) and
                isinstance(sha, str) and re.fullmatch(r"[0-9a-f]{40}", sha),
                "Production provenance requires an exact repository/revision")
        require(all(p not in (".", "..") for p in repository.split("/")), "Unsafe repository")
        body = ('<p>Framework source: <a data-reference="github" href="https://github.com/' +
                html.escape(repository, quote=True) + '/blob/' + sha + '/' + quote(path, safe='/') +
                '">GitHub @ ' + sha + '</a>. Delivery and approval status are external records.</p>\n')
        title = "Framework retrieval"
    elif publication_type == "synthetic-production-candidate":
        body = '<p>SIMULATION ONLY — no production authority or publication.</p>\n'
    else:
        body = '<p>LOCAL CANDIDATE — no public release approval.</p>\n'
    body += md.renderer.render(tokens, md.options, {})
    return page(body, title, images=bool(inline_images), stylesheet=stylesheet,
                search_metadata=search_metadata), sorted(
        refs.issues, key=lambda x: (x["document"], x["target"], x["reason"]))

"""Local release simulation and fail-closed workflow entry points."""
import argparse
import os
from pathlib import Path
import re
import sys
import tempfile
from publication_common import git, require
from publication_release import AUTHORITATIVE_REPOSITORY, hash_value, sha
from publication_simulation import Fixture, simulate


def validate_request(repository, ref, event, workflow_ref, source, previous, target):
    require(repository == AUTHORITATIVE_REPOSITORY and ref == 'refs/heads/main' and event == 'workflow_dispatch' and
            workflow_ref == repository+'/.github/workflows/publish-framework.yml@refs/heads/main',
            'Manual workflow must run from trusted main in the authoritative repository')
    sha(source)
    hash_value(previous)
    require(target == 'mock://framework-retrieval', 'Production targets are disabled in this workflow revision')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    sub.add_parser('guard')
    demo = sub.add_parser('simulate')
    demo.add_argument('--output', type=Path, required=True)
    demo.add_argument('--preparation-id', default='synthetic-review')
    disabled = sub.add_parser('disabled-production')
    disabled.add_argument('--phase', choices=('prepare', 'approve', 'archive', 'deploy', 'verify', 'record'), required=True)
    args = parser.parse_args()
    try:
        if args.command == 'disabled-production':
            require(False, 'NON-OPERATIONAL BOUNDARY: production adapters and authorization enforcement are not enabled')
        if args.command == 'guard':
            env = os.environ
            validate_request(env.get('GITHUB_REPOSITORY'), env.get('GITHUB_REF'), env.get('GITHUB_EVENT_NAME'),
                             env.get('GITHUB_WORKFLOW_REF'), env.get('REQUESTED_SOURCE_SHA'),
                             env.get('EXPECTED_CHECKPOINT_SHA'), env.get('PUBLICATION_TARGET'))
            require(git('.', 'rev-parse', 'HEAD').decode().strip() == sha(env.get('GITHUB_SHA')), 'Trusted builder checkout mismatch')
            git('.', 'cat-file', '-e', env['REQUESTED_SOURCE_SHA']+'^{commit}')
            git('.', 'merge-base', '--is-ancestor', env['REQUESTED_SOURCE_SHA'], 'refs/remotes/origin/main')
            print('Trusted manual context and input formats validated. Production remains disabled; only fixtures will run.')
        else:
            require(re.fullmatch(r'[A-Za-z0-9_.:-]{1,90}', args.preparation_id), 'Malformed preparation id')
            with tempfile.TemporaryDirectory(prefix='publication-synthetic-') as tmp:
                fixture = Fixture(Path(tmp)/'repo')
                result = simulate(args.output, fixture, args.preparation_id)
            print(f'SIMULATION ONLY: {result["final_state"]}; exact-byte failed-deployment retry verified. Output: {args.output}')
        return 0
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print(f'Release control rejected: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())

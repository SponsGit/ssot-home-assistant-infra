"""Only tiny synthetic units created by hosted_rehearsal.sh in a private namespace."""
import os
from pathlib import Path
import tempfile

import vault

if __name__ == '__main__':
    assert __debug__ and os.environ['RUNNER_ENVIRONMENT']=='github-hosted'
    root=Path(os.environ['ISOLATED_FIXTURE'])
    assert root.parent==Path('/tmp') and root.name.startswith('isolation-ci.')
    cold=root/'cold'
    out=root/'archive'
    trial=root/'recovery'
    size=vault.inventory(cold)
    plan=dict(destination=str(out),restore=str(trial),margin=1024,coverage=vault.REQUIRED,
              free_quota={str(out):32000000,str(trial):32000000},
              units=dict(sample=dict(sealed=str(cold),expected=size,covers=sorted(vault.SCOPE))))
    witness=vault.backup(plan,'a'*64)
    assert vault.restore(plan,'a'*64,witness)
    assert (trial/'sample/scripts/task').read_text()=='fixture\n'
    assert vault.inventory(trial/'sample')==size
    print('PASS synthetic cold recovery')

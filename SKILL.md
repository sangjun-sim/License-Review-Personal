---
name: lrp
description: Review the dependency licenses of a personal project before its source is published, write LICENSE.md and NOTICE.md only from verified license texts, keep report.md and license.json as gitignored internal records, and hand off to the owner for a signed commit. Use when someone asks to "review licenses (or licences) in this project" before open-sourcing it on GitHub or a similar host.
---

# Personal license review

For one person publishing their own source repository for free. Use the `license-review` skill instead when compiled binaries, bundled runtimes, container images, hosted builds or paid terms are involved, or when someone other than the owner must approve. Stop and say so as soon as you find one of those.

**This is not legal advice.**

## Files you may touch

| File | Committed | Purpose |
|---|---|---|
| `LICENSE.md` | yes | the owner's chosen license, exact text |
| `NOTICE.md` | yes | third-party notices and dependency list |
| `report.md` | no | verdict and reasons, internal |
| `license.json` | no | inventory, verdict and file hashes, internal |
| `.gitignore` | yes | append `report.md` and `license.json` if absent |

Touch no other file. If `LICENSE`, `NOTICE`, `THIRD_PARTY_NOTICES` or similar files already exist, leave them alone and list them in `report.md`; overwrite only with the owner's approval. If `report.md` or `license.json` is already tracked, ask before running `git rm --cached`. Never write a commit message, commit, sign or push.

## Steps

0. **Choose the project license first.** If the repository already declares one, ask whether to keep it. Otherwise show the table in [Choosing a license](#choosing-a-license) and let the owner choose. Also ask for the copyright holder name and year. Do not choose for them.
1. **Freeze the review target.** Bundle the refs that will become public and record the hash in `license.json` under `candidate`. The bundle only fixes what was reviewed; it does not contain third-party license texts.
   ```sh
   git bundle create ../<repo>-review.bundle <branch> --tags
   shasum -a 256 ../<repo>-review.bundle
   ```
2. **Inventory dependencies** into `license.json`. Read every manifest and lockfile (direct and transitive) and every copy of third-party code inside the repository (vendored folders, committed `node_modules`, wheels, fonts or data shipped as dependencies). For each entry record `name`, exact `version`, `license` (SPDX expression), `evidence`, `redistributed` (true when the copy is inside the repository) and `status`.
3. **Verify license texts. Never guess.** Read the text only from a source tied to the exact version: the installed distribution's metadata (`*.dist-info/licenses/`, `node_modules/<pkg>/LICENSE`), the published package of that version, or the upstream tag of that version. Record the source and its SHA-256 in `evidence`. If no such text exists, use `NOASSERTION` and `hold`.
4. **Decide each entry.**
   - `hold`: license unknown or without text, conflicting declarations, non-open-source terms (for example SSPL, BUSL, Commons Clause), or incompatible with the chosen project license.
   - A copy inside the repository (`redistributed: true`) is also `hold` when its license text or required notice cannot be shipped in `NOTICE.md`.
   - A dependency only named in a manifest is `hold` only when its license is unknown or conflicts with the chosen license; otherwise `pass`, or `warn` with the reason in `report.md`.
5. **Scan for secrets** in the whole history that will be public. No match does not mean no secret; say that in `report.md`.
   ```sh
   git log -p --all | grep -nE '(AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----|ghp_[A-Za-z0-9]{36}|sk-[A-Za-z0-9]{20,}|password\s*=)'
   git log --all --name-only --format= | sort -u | grep -E '\.env$|\.pem$|id_rsa|credentials'
   ```
   A finding is `HOLD`. Rewriting history needs the owner's approval. Record only the commit and file in `report.md`, never the secret itself.
6. **Write `report.md`.** Give the verdict `PASS` or `HOLD`. For each `hold` (and each `warn`) write exactly three sentences: what the problem is, the evidence, and the owner's options. Add `report.md` and `license.json` to `.gitignore`.
7. **On `PASS`, write `LICENSE.md` and `NOTICE.md`, then re-verify.**
   - `LICENSE.md`: the exact license text from the SPDX License List (`https://spdx.org/licenses/<ID>.txt`) with the holder and year filled in.
   - `NOTICE.md`: for each `redistributed` entry, its name, version, path, copyright line and full license text; then a list of manifest-only dependencies with version and SPDX ID, marked as not included in the repository.
   - Re-run steps 2 to 4 against the result. Then record the SHA-256 of `LICENSE.md`, `NOTICE.md` and `report.md` under `files` in `license.json`.
8. **Hand off for signature.** Tell the owner to review `report.md` and sign the commit themselves with their own message:
   ```sh
   git add LICENSE.md NOTICE.md .gitignore
   git commit -S
   python3 <skill-dir>/scripts/check_personal.py .
   ```
   If commit signing is not configured, point to Git's signing setup (`gpg.format ssh`, `user.signingkey`, `gpg.ssh.allowedSignersFile`) and stop. `check_personal.py` exits `0` only when HEAD is a trusted signed commit, the verdict is `PASS`, HEAD's `LICENSE.md` and `NOTICE.md` match the recorded hashes, `report.md` is unchanged, and the internal files are not committed.

On `HOLD`, stop after step 6 and report the blockers. Resume from step 2 after the owner resolves them.

## license.json

```json
{
  "mode": "personal",
  "project_license": "MIT",
  "candidate": {"bundle": "../myproj-review.bundle", "sha256": "<bundle sha256>"},
  "verdict": "PASS",
  "components": [
    {"name": "requests", "version": "2.32.3", "license": "Apache-2.0",
     "evidence": "site-packages/requests-2.32.3.dist-info/licenses/LICENSE sha256:<hash>",
     "redistributed": false, "status": "pass"}
  ],
  "secrets_scan": "git log -p --all with the patterns in step 5: no match",
  "files": {"LICENSE.md": "<sha256>", "NOTICE.md": "<sha256>", "report.md": "<sha256>"}
}
```

`verdict` is `PASS` or `HOLD`. `status` is `pass`, `warn` or `hold`.

## Choosing a license

| License | Others may | Others must | Fits when |
|---|---|---|---|
| MIT | use, change, sell, keep changes closed | keep the copyright and license text | you want the widest reuse |
| Apache-2.0 | same as MIT, with an explicit patent grant | keep notices, mark changed files, pass on `NOTICE` | patents matter or contributors are companies |
| GPL-3.0-only / -or-later | use, change, sell | release the source of distributed changes under the GPL | you want improvements to stay open |

A project that includes a copy of GPL code (`redistributed: true`) generally cannot be released under MIT or Apache-2.0. A manifest-only GPL dependency is a `warn` for MIT or Apache-2.0 projects, because people who later distribute the combined program take on GPL terms. Point to <https://choosealicense.com> for other licenses.

## Limits

- The review covers declared and included dependencies. It does not detect code copied into the project with its attribution removed, including code an AI assistant reproduced.
- Grep-based secret scanning misses many formats.
- The signed commit proves who published the files, not that the owner read `report.md`.

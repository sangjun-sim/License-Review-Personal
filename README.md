# License Review for Personal use (lrp)

Before you open-source a personal project, invoke `$lrp` in Codex. It checks your dependencies' licenses,
fixes what it can, re-checks, and leaves you to sign the result.

1. You choose the project license first (MIT, Apache-2.0, GPL-3.0, ...).
2. The agent lists every dependency and every third-party copy in the repository.
3. It reads license texts only from sources tied to the exact version. It never
   guesses a license.
4. It stops with `HOLD` on unknown or conflicting licenses, non-open-source terms,
   copies it cannot attribute, or secrets in the Git history.
5. On `PASS` it writes `LICENSE.md` and `NOTICE.md`, re-checks them, and asks you
   to make a signed commit yourself.

**It is not legal advice.**

## Install

From this folder, link the skill into your Codex user skills directory.

```sh
mkdir -p "$HOME/.agents/skills"
ln -s "$PWD" "$HOME/.agents/skills/lrp"
```

## Use

```text
$lrp Review licenses in this project before I publish it on GitHub.
```

After a `PASS`:

```sh
git add LICENSE.md NOTICE.md .gitignore
git commit -S
python3 ~/.agents/skills/lrp/scripts/check_personal.py .
```

`check_personal.py` exits `0` only when HEAD is a trusted signed commit, the
verdict is `PASS`, the committed `LICENSE.md` and `NOTICE.md` match the reviewed
files, `report.md` is unchanged, and the internal files are not committed.
Commit signing must be set up in Git (`gpg.format ssh`, `user.signingkey`,
`gpg.ssh.allowedSignersFile`, or GPG).

## Tests

```sh
python3 -m unittest discover -s tests
```

Requires Git and OpenSSH `ssh-keygen` with `-Y` support.

## License

MIT. See [LICENSE](LICENSE).

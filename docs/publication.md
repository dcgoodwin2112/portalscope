# Public checkpoint checklist

PortalScope pairs a public product with private local experiments. A Git
push publishes every reachable commit in its range. Removing a file from
the last commit cannot remove it from earlier commits.

## Review the boundary

Confirm the remote, base branch and proposed tip. Fetch the intended
public base. For stacked PRs use the previous reviewed branch as BASE.
Use a clean checkout if any original commit was private. Preserve the
original branch locally, transfer the approved files and compare the
result against the source. Omit local grants and never copy a whole
working directory into a public checkout.

```sh
git status --short --branch
git remote get-url origin
git merge-base --is-ancestor "$BASE" HEAD
git log --format=fuller "$BASE"..HEAD
git diff --check "$BASE"...HEAD
git diff --stat "$BASE"...HEAD
git rev-list --objects "$BASE"..HEAD
```

Inspect the range locally. Treat the output as sensitive until reviewed.
Scan the object contents, inspect credentials flagged in fixtures, review
URLs and local paths, and check any screenshots and metadata. Check
licenses, sample provenance, sensitive columns, HTML embeds and generated
archives. Compare package contents to the intended runtime assets.
Unverified files stay local. If a credential may already have escaped,
stop distribution and notify the owner privately.

## Record verification

Follow [AGENTS.md](../AGENTS.md) and [REVIEWERS.md](../REVIEWERS.md).
Run the relevant suites in clean environments with and without the
validation extra. Build and install a wheel in a fresh environment. Run
the CLI checks and exercise affected views against disposable fixtures.
Use an approved test target for anything beyond loopback. State which
checks ran, who performed them, what was skipped and why. CI runs
manually. Release validation is separate from PR preparation.

## Send only the intended branch

Confirm the approved target repository, account, ref and PR text. Use
the repository's verified contributor addresses and preserve authorship
in squash commits. For approved publication, use the specific ref.

```sh
git -c push.followTags=false push origin "HEAD:refs/heads/$BRANCH"
git ls-remote --heads origin "refs/heads/$BRANCH"
```

Compare the printed SHA to `git rev-parse HEAD`. Open the PR against the
reviewed base. Include any dependencies and separate tested behavior
from recommendations. Never use mirror, bulk branch, force or tag pushes
for a checkpoint. Do not merge a dependency by squash without updating
and revalidating any downstream branches. Stop at the PR unless the
owner has also authorized integration or release.

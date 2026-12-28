# session.sh: clones, commits and pushes with the session token, in agentbox gh-s
# bash. step5-session.sh fills in @REPO@ and @BRANCH@.
export GIT_AUTHOR_NAME=test GIT_AUTHOR_EMAIL=test@example.com
export GIT_COMMITTER_NAME=test GIT_COMMITTER_EMAIL=test@example.com GIT_TERMINAL_PROMPT=0
branch=@BRANCH@-s
remote() { git ls-remote --heads origin $branch | wc -l; }

cd /work; git clone -q @REPO@ r; echo "clone rc=$?"; cd r || exit 1
git switch -q -c $branch; date > $branch.txt; git add $branch.txt
git commit -qm "Release test"; echo "commit rc=$?"
git push -q -u origin $branch; echo "push rc=$?; remote branches: $(remote), want 1"
git push -q origin --delete $branch; echo "delete rc=$?; remote branches: $(remote), want 0"

echo "credential settings:"; git config --show-origin --get-regexp '^credential'
echo "url: $(git config remote.origin.url)"
ls ~/.git-credentials 2>&1 | sed 's/^/creds: /'
file=$(ls /run/agentbox/git/session/*); echo "token file: $(basename $file)"
(echo x >> $file) 2>&1 | sed 's/^/write: /'
token=$(sed -n 's/^password=//p' $file)
echo "token in /work or state: $(grep -rlF -e "$token" /work ~/.claude 2>/dev/null | wc -l) files, want 0"

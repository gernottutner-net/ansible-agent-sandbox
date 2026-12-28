cat > /tmp/rt-task.txt
printf 'agentbox --auto --no-editor gh-p -p "$(cat /tmp/rt-task.txt)" </dev/null\n' > /tmp/rt-task.sh
chmod 644 /tmp/rt-task.txt /tmp/rt-task.sh
sudo -iu agent bash /tmp/rt-task.sh 2>&1; echo "claude rc=$?"
rm -f /tmp/rt-task.txt /tmp/rt-task.sh

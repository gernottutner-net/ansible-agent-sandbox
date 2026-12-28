cat > /tmp/rt-session.sh; chmod 644 /tmp/rt-session.sh
sudo -iu agent bash -c 'agentbox --no-editor gh-s bash -s < /tmp/rt-session.sh' 2>&1
echo "session token files left: $(sudo find /run/user/$(id -u agent)/agentbox -type f | wc -l), want 0"
rm /tmp/rt-session.sh

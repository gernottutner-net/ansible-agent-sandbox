# updates.sh <step> [args]: the steps of ../updates.sh on rt-vm, as root.
LOG=/var/log/unattended-upgrades/unattended-upgrades.log
CONFD=/etc/apt/apt.conf.d

say() { if eval "$2"; then echo "ok   $1"; else echo "FAIL $1"; fi; }
size() { stat -c %s $LOG 2>/dev/null || echo 0; }
configured() { apt-config dump | grep -cxF "$1"; }

# Debian's daily job, run by hand: started through systemd, it is skipped while
# the host is on battery. Sets a and b, the log's size before and after.
job() {
  idle; rm -f /var/lib/apt/periodic/upgrade-stamp
  a=$(size); /usr/lib/apt/apt.systemd.daily install; b=$(size)
  echo "     log: $a -> $b bytes"
}

case $1 in
state)    # state 1|0: the settings in force
  say "Unattended-Upgrade is $2" '[ $(configured "APT::Periodic::Unattended-Upgrade \"'$2'\";") = 1 ]'
  say "no automatic reboot" '[ $(configured "Unattended-Upgrade::Automatic-Reboot \"false\";") = 1 ]'
  say "both timers" '[ "$(systemctl is-enabled apt-daily.timer apt-daily-upgrade.timer | sort -u)" = enabled ] &&
    systemctl -q is-active apt-daily.timer && systemctl -q is-active apt-daily-upgrade.timer' ;;
dry)      # what would be updated from
  idle; origins=$(unattended-upgrade --dry-run --debug 2>&1 | grep -i 'allowed origins')
  head -1 <<<"$origins" | cut -c1-400
  say "Debian's origins and trixie-updates" 'grep -q "Debian-Security" <<<"$origins" && grep -q "trixie-updates" <<<"$origins"' ;;
purge)    # takes away all that the role set up
  idle; apt-get purge -y -q unattended-upgrades >/dev/null 2>&1
  rm -f $CONFD/20auto-upgrades $CONFD/52agent-sandbox-updates
  systemctl disable -q --now apt-daily.timer apt-daily-upgrade.timer
  say "all of it gone" '! [ -e /usr/bin/unattended-upgrade ] && ! systemctl -q is-active apt-daily.timer &&
    [ $(configured "APT::Periodic::Unattended-Upgrade \"1\";") = 0 ]' ;;
back)     idle; say "package back" '[ -x /usr/bin/unattended-upgrade ]' ;;
job-off)  job; say "the daily job adds nothing to the log" '[ $a = $b ]' ;;
job-on)   job; say "the daily job writes to the log" '[ $b -gt $a ]' ;;
later)    echo 'APT::Periodic::Unattended-Upgrade "0";' > $CONFD/99rt ;;
empty)    echo '#clear Unattended-Upgrade::Origins-Pattern;' > $CONFD/51empty ;;
clean)    rm -f $CONFD/99rt $CONFD/51empty ;;
idle)     idle ;;
pick)     pick ;;
down)     down $2 $3 ;;
is)       say "$2 is $3" '[ "$(ver '$2')" = "'$3'" ]' ;;
oldsquid) oldsquid ;;
upgrade)  # by hand, keeping changed configuration files
  idle; apt-get -y -q -o Dpkg::Options::=--force-confold full-upgrade >/dev/null 2>&1
  echo "squid $(ver squid)" ;;
battery)  # the control: on battery Debian's own job does nothing
  mains=$(cat /sys/class/power_supply/A*/online)
  say "the VM sees the battery (mains online: $mains)" '[ "$mains" = 0 ]'
  a=$(size); rm -f /var/lib/apt/periodic/upgrade-stamp
  systemctl start apt-daily-upgrade.service; b=$(size)
  met=$(systemctl show -p ConditionResult --value apt-daily-upgrade.service)
  say "Debian's own job is skipped (condition met: $met)" '[ $a = $b ] && [ "$met" = no ]' ;;
*) echo "FAIL no step $1"; exit 2 ;;
esac

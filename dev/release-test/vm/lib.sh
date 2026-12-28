# lib.sh: functions for the scripts that run on rt-vm as root; vm_script in
# config.sh puts them in front.
export LC_ALL=C.UTF-8 DEBIAN_FRONTEND=noninteractive

# apt's daily jobs start by themselves, after boot or when their timers come
# back: waits until none runs.
idle() {
  local i
  for i in $(seq 120); do
    [ -z "$(systemctl list-units --no-legend --state=active,activating \
      apt-daily.service apt-daily-upgrade.service agentbox-web-update.service)" ] && return 0
    sleep 2
  done
  echo "FAIL apt's daily jobs still run"; return 1
}

ver() { dpkg-query -W -f '${Version}' "$1"; }

# An installed package with an older version in the archive, whose downgrade
# touches nothing else. Prints: name old current
pick() {
  apt-cache madison $(dpkg-query -W -f '${Package}\n' |
      grep -vE '^(linux-|libc|systemd|squid|podman|openssh|unattended|apt$|dpkg$)') 2>/dev/null |
    awk -F'|' '{gsub(/ /,"")} !/Sources/ && !s[$1,$2]++ {print $1, $2}' |
    while read -r p v; do
      c=$(ver $p 2>/dev/null) || continue
      dpkg --compare-versions "$v" lt "$c" || continue
      [ "$(apt-get -s install --allow-downgrades "$p=$v" 2>/dev/null </dev/null | grep -cE '^(Inst|Remv)')" = 1 ] &&
        { echo "$p $v $c"; break; }
    done
}

# down <package> <version>
down() {
  idle; apt-get install -y -q --allow-downgrades "$1=$2" >/dev/null 2>&1
  [ "$(ver $1)" = "$2" ] && echo "ok   downgraded: $1 to $2" || echo "FAIL $1 is $(ver $1), not $2"
}

# The archive's Squid package with a lower version and another squid.conf: its
# update then asks about the file. Prints the path of the new package.
repack() {
  local d; d=$(mktemp -d); chmod 755 $d
  ( cd $d; apt-get download -q squid >/dev/null 2>&1; mv squid_*.deb in.deb
    dpkg-deb -R in.deb t
    echo '# rt: another version of this file' >> t/etc/squid/squid.conf
    sed -i -E 's/^(Version: .*)$/\1~rt1/' t/DEBIAN/control
    dpkg-deb --root-owner-group -b t out.deb >/dev/null )
  echo $d/out.deb
}

oldsquid() {
  local before deb; idle
  before=$(sha256sum < /etc/squid/squid.conf); deb=$(repack)
  dpkg -i --force-confold --force-downgrade $deb >/dev/null 2>&1
  [[ "$(ver squid)" = *~rt1 ]] && echo "ok   squid is $(ver squid)" || echo "FAIL squid is $(ver squid)"
  [ "$before" = "$(sha256sum < /etc/squid/squid.conf)" ] && echo "ok   squid.conf as before" || echo "FAIL squid.conf changed"
}

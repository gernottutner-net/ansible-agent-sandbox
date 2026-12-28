# step4.sh: the README's "Check the sandbox", on rt-vm as agent.
img=docker.io/library/debian:trixie-slim
echo "1 limit"; podman run --rm --memory=2g $img cat /sys/fs/cgroup/memory.max
echo "2 apt"; podman run --rm $img apt-get update 2>&1 | tail -2
echo "3 denied"; podman run --rm $img bash -c '
  p=${https_proxy#http://}; p=${p%/}
  exec 3<>/dev/tcp/${p%:*}/${p##*:}
  printf "CONNECT example.com:443 HTTP/1.1\r\nHost: example.com:443\r\n\r\n" >&3
  head -1 <&3'
echo "4 bypass"; podman run --rm $img bash -c 'timeout 10 bash -c "exec 3<>/dev/tcp/1.1.1.1/443" && echo OPEN'
echo "5 resolver"; podman run --rm $img getent hosts deb.debian.org; echo $?
echo "6 launcher"; agentbox smoke bash -c 'id
  cat /sys/fs/cgroup/memory.max /sys/fs/cgroup/pids.max /sys/fs/cgroup/cpu.max
  claude --version' < /dev/null
rmdir ~/projects/smoke ~/.agentbox/smoke
echo "left: [$(ls -A ~/projects ~/.agentbox | tr '\n' ' ')]"

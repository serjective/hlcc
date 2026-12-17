#!/usr/bin/env python3
"""Runs more of a Linux kernel that hlcc compiled: a disk, modules, a network.

    check_kernel_devices.py EMULATOR IMAGE INITRAMFS DISK

EMULATOR is skopjemu-aarch64, IMAGE an Arm64 defconfig kernel built by hlcc,
INITRAMFS one with BusyBox at /bin/busybox that ends in a shell, and DISK
the ext4 image scripts/make_kernel_test_disk.sh makes from the same build:
the kernel's modules under /lib/modules, a file and its md5 sum, and an
empty Btrfs file system in RAID6 over four image files. Writes to the image
are discarded.

The machine is skopjemu's second virtual machine with four processors. It
is booted twice:

1. With the disk on virtio-blk. The ext4 file system is read and written;
   modules are loaded with modprobe (their dependencies with them), used
   (an overlay mount, a veth pair in a bridge, IPv6 loopback) and two of
   them unloaded. Btrfs is mounted in RAID6 over four loop devices, 8 MB
   are written (computing both parities), two of the devices are wiped,
   and the file must read back the same from the two that are left: the
   kernel's RAID6 recovery, which is NEON code, rebuilds it.
2. With a virtio network card behind the emulator's user-mode NAT. An
   address is leased over DHCP and a file is fetched over TCP from a server
   this script runs on the host.

In about one network boot in five this emulator stops completing transmits
(the kernel's "TX timeout" watchdog fires), with a gcc-built kernel as often
as with hlcc's; such a boot is repeated, up to twice. The fetch itself is
tried several times because a first ARP request sometimes goes unanswered.
"""
import hashlib
import http.server
import os
import pathlib
import select
import subprocess
import sys
import tempfile
import threading
import time

PROMPT = b"skopjemu-linux# "
MODULES = ["overlay", "ipv6", "bridge", "veth", "fuse", "nbd", "btrfs"]
GREETING = "hello from the host 67"
BAD = "'oops|panic|BUG:|unable to handle|WARNING:|Call trace'"

DISK_SCRIPT = f"""B=/bin/busybox
$B mkdir -p /mnt /t /r /lib/modules && mount -t ext4 /dev/vda /mnt && echo "T mount ok"
mount --bind /mnt/lib/modules /lib/modules
echo "T ext4-read $($B md5sum < /mnt/numbers.txt | $B cut -d' ' -f1) $($B cat /mnt/numbers.md5)"
$B dd if=/dev/urandom of=/mnt/random.bin bs=1024 count=4096 2>/dev/null; $B sync
a=$($B md5sum < /mnt/random.bin); echo 3 > /proc/sys/vm/drop_caches; b=$($B md5sum < /mnt/random.bin)
[ "$a" = "$b" ] && echo "T ext4-write same" || echo "T ext4-write DIFFER"
mount -t tmpfs none /t
for m in {' '.join(MODULES)}; do $B modprobe $m && echo "T modprobe $m"; done
echo "T modules-loaded $($B lsmod | $B tail -n +2 | $B wc -l)"
$B mkdir -p /t/up /t/work /t/merged
mount -t overlay overlay -o lowerdir=/mnt/lower,upperdir=/t/up,workdir=/t/work /t/merged && echo "T overlay-lower $($B cat /t/merged/note.txt)"
echo changed > /t/merged/note.txt; echo "T overlay-upper $($B cat /t/up/note.txt) / $($B cat /mnt/lower/note.txt)"
$B ip link add v0 type veth && $B ip link set v0 up && $B ip link set veth0 up && echo "T veth $($B ip -o link | $B grep -c 'veth0@v0\\|v0@veth0')"
$B brctl addbr br0 && $B brctl addif br0 veth0 && $B ip link set br0 up && echo "T bridge $($B brctl show | $B grep -c veth0)"
$B ip link set lo up; $B ping -6 -c 1 -W 2 ::1 >/dev/null 2>&1 && echo "T ping6 ok"
$B umount /t/merged; $B ip link del v0; $B ip link del br0; $B rmmod veth && $B rmmod overlay && echo "T rmmod ok"
echo "T raid6-recovery $($B dmesg | $B grep -c 'raid6: using neon recovery algorithm')"
for i in 0 1 2 3; do $B losetup /dev/loop$i /mnt/raid/disk$i.img; done
mount -t btrfs -o device=/dev/loop0,device=/dev/loop1,device=/dev/loop2,device=/dev/loop3 /dev/loop0 /r && echo "T btrfs-raid6 mounted"
$B dd if=/dev/urandom of=/r/payload.bin bs=1048576 count=8 2>/dev/null; $B sync
before=$($B md5sum < /r/payload.bin); $B umount /r
for i in 1 2; do $B losetup -d /dev/loop$i; $B dd if=/dev/zero of=/mnt/raid/disk$i.img bs=1048576 count=160 conv=notrunc 2>/dev/null; done
mount -t btrfs -o degraded,device=/dev/loop0,device=/dev/loop3 /dev/loop0 /r && echo "T btrfs-degraded mounted"
echo 3 > /proc/sys/vm/drop_caches; after=$($B md5sum < /r/payload.bin)
[ -n "$before" ] && [ "$before" = "$after" ] && echo "T btrfs-degraded same" || echo "T btrfs-degraded DIFFER"
echo "T processors $($B grep -c processor /proc/cpuinfo)"
echo "T dmesg-bad $($B dmesg | $B grep -ci -E {BAD})"
echo T-END
"""
DISK_WANTED = ["mount ok", "ext4-write same"] + [f"modprobe {name}" for name in MODULES] + [
    "overlay-lower from the lower layer", "overlay-upper changed / from the lower layer", "veth 2", "bridge 1", "ping6 ok",
    "rmmod ok", "raid6-recovery 1", "btrfs-raid6 mounted", "btrfs-degraded mounted", "btrfs-degraded same", "processors 4",
    "dmesg-bad 0"]

NET_SCRIPT = f"""B=/bin/busybox
$B ifconfig eth0 up; $B udhcpc -i eth0 -n -q -t 5 -T 1 -s /bin/true 2>&1 | $B grep -q obtained && echo "T dhcp lease"
$B ifconfig eth0 10.0.2.15 netmask 255.255.255.0
got=""; n=0; while [ -z "$got" ] && [ $n -lt 8 ]; do n=$((n+1)); got=$($B wget -q -T 2 -O - http://10.0.2.2:PORT/hello.txt 2>/dev/null | $B head -1); done
echo "T http $got"
echo "T dmesg-bad $($B dmesg | $B grep -ci -E {BAD})"
echo T-END
"""
NET_WANTED = ["dhcp lease", f"http {GREETING}", "dmesg-bad 0"]


class Guest:
    """One boot of the machine, driven through its serial console."""

    def __init__(self, emulator, image, initramfs, devices):
        command = [emulator, "--machine", "virt-aarch64-v2", "--cpus", "4", "--ram-mib", "1024", "--kernel", image,
                   "--initrd", initramfs, "--timeout-ms", "120000"] + devices
        self.process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.seen = bytearray()

    def fail(self, message):
        self.process.kill()
        console = self.seen[-4000:].decode("utf-8", "replace")
        sys.exit(f"FAIL kernel devices: {message}\n--- console ---\n{console}")

    def wait_for(self, text, seconds):
        """Reads the console until `text` appears; returns what came since the call."""
        start = len(self.seen)
        deadline = time.time() + seconds
        while text not in self.seen[start:]:
            if time.time() > deadline:
                self.fail(f"no {text!r} within {seconds} s")
            ready, _, _ = select.select([self.process.stdout], [], [], 0.2)
            if ready:
                data = os.read(self.process.stdout.fileno(), 65536)
                if not data:
                    self.fail(f"the emulator ended before {text!r}")
                self.seen.extend(data)
        return self.seen[start:].decode("utf-8", "replace").replace("\r", "")

    def send(self, text):
        self.process.stdin.write(text.encode())
        self.process.stdin.flush()

    def run(self, script, seconds):
        """Types `script` into a file in the guest, runs it, and returns its "T" lines."""
        self.send("cat > /run.sh <<'HLCC_END'\n")
        for line in script.splitlines():
            self.send(line + "\n")
            time.sleep(0.02)
        self.send("HLCC_END\nsh /run.sh\n")
        output = self.wait_for(b"\nT-END", seconds)
        return [line[2:] for line in output.splitlines() if line.startswith("T ")]

    def power_off(self):
        self.send("poweroff -f\n")
        try:
            status = self.process.wait(timeout=30)
        except subprocess.TimeoutExpired:
            self.fail("the machine did not power off")
        if status != 0:
            self.fail(f"the emulator ended with status {status}")


def boot(emulator, image, initramfs, devices):
    guest = Guest(emulator, image, initramfs, devices)
    banner = guest.wait_for(PROMPT, 60)
    version = banner.split("Linux version", 1)[-1].splitlines()[0]
    if "hlcc" not in version and not os.environ.get("HLCC_CHECK_ANY_COMPILER"):
        guest.fail("the kernel does not say that hlcc compiled it")
    return guest


def require(guest, answers, wanted):
    missing = [line for line in wanted if line not in answers]
    if missing:
        guest.fail("the guest did not report: " + "; ".join(missing))


def serve_greeting():
    """A web server on the host's loopback with one file; returns its port."""
    served = tempfile.mkdtemp(prefix="hlcc-kernel-www-")
    pathlib.Path(served, "hello.txt").write_text(GREETING + "\n")

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *arguments, **named):
            super().__init__(*arguments, directory=served, **named)

        def log_message(self, *arguments):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Quiet)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server.server_address[1]


def main():
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    emulator, image, initramfs, disk = sys.argv[1:]

    guest = boot(emulator, image, initramfs, ["--disk", disk, "--disk-format", "raw", "--disk-ephemeral"])
    disk_answers = guest.run(DISK_SCRIPT, 120)
    require(guest, disk_answers, DISK_WANTED)
    sums = [line.split() for line in disk_answers if line.startswith("ext4-read ")]
    if not sums or len(sums[0]) != 3 or sums[0][1] != sums[0][2]:
        guest.fail("the file read from ext4 does not have its recorded md5 sum")
    guest.power_off()

    port = serve_greeting()
    stalled = 0
    while True:
        guest = boot(emulator, image, initramfs, ["--net", "user"])
        answers = guest.run(NET_SCRIPT.replace("PORT", str(port)), 90)
        if b"TX timeout" in guest.seen and stalled < 2:
            stalled += 1
            guest.process.kill()
            continue
        require(guest, answers, NET_WANTED)
        guest.power_off()
        break

    digest = hashlib.sha256(pathlib.Path(image).read_bytes()).hexdigest()[:12]
    reports = len(DISK_WANTED) + 1 + len(NET_WANTED)
    loaded = [line.split()[1] for line in disk_answers if line.startswith("modules-loaded ")]
    print(f"runs   image {digest}: ext4 on virtio-blk; {loaded[0] if loaded else '?'} modules loaded by modprobe; overlay, veth and "
          "bridge, IPv6; Btrfs RAID6 read back with two of four devices wiped; DHCP and TCP over virtio-net; 4 processors")
    again = f"; {stalled} network boot(s) repeated after a transmit stall" if stalled else ""
    print(f"PASS kernel devices ({reports} guest reports in two boots, clean power-offs{again})")


if __name__ == "__main__":
    main()

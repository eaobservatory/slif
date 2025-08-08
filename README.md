# Setup

```
# cp slif.socket slif@.service /etc/systemd/system
# systemctl daemon-reload
# systemctl enable --now slif.socket
```

In a separate console

```
# nc 127.0.0.1 1987
```

Check the group of the PTY that the symlink /tmp/tcs0 points to.
The user that will send the serial TCS commands needs to be in this group!

# Serial Line Interface

<img src="svg/diagram.svg" alt="system diagram"/>

# Setup

```
$ cd systemd/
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

The status of the socket can be checked with,

```
# systemctl status slif.socket
```

The number of accepted connections and the current connection status are of particular interest.


# Test Connection

Usually the TCS is that which connects on the TCP port which then causes the symlink /tmp/tcs0 to be created.

We can simulate this connection using Ncat.

```
$ nc <host>:1987
```

Now you can echo serial commands into /tmp/tcs0, which should show up in Ncat.

```
$ echo "Hello world" > /tmp/tcs0
```

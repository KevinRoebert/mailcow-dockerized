# Private Mailcow UI listener

The default configuration leaves the existing web routing unchanged. Three independent hardening modes are available:

- Set `UI_HTTPS_PORT=8443` and merge `docker-compose.override.yml` from this directory into the repository's root `docker-compose.override.yml`. This removes the Mailcow UI from the public listeners and serves it on `https://MAILCOW_HOSTNAME:8443`.
- Set `UI_HTTPS_BIND` to the host address that should publish the private listener. It defaults to `127.0.0.1`; use a VPN interface address or another explicit address as needed. Merge the ports snippet with any existing override instead of replacing unrelated settings.
- Optionally set `UI_ALLOW_FROM` to a comma- or space-separated list of client CIDRs. This restricts UI requests, not the public mail, discovery and SOGo endpoints on that listener.

`UI_AUTH_BASIC=y` can be used independently of the private listener or together with it. Before enabling it, create the password file interactively:

```bash
htpasswd -c data/conf/nginx/ui.htpasswd uiadmin
```

Do not commit `ui.htpasswd`. The file is ignored by Git and mounted into NGINX at `/etc/nginx/conf.d/ui.htpasswd`. Remove `-c` when adding users later.

Public SOGo webmail, CalDAV/CardDAV, ActiveSync, MTA-STS, Autodiscover/Autoconfig, ACME and token/credentials-protected service endpoints do not use this additional Basic authentication. Unknown application paths stay protected by the UI policy.

Recreate `nginx-mailcow` after changing these settings and the Compose override. A plain NGINX reload does not render the templates or change published host ports.

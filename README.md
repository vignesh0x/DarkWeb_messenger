# Hosting Your Own .onion Website on Linux (Beginner Guide)

This guide walks through setting up a **Tor hidden service** so your website gets a `.onion` address. It's written for **Linux only** (tested on Debian/Ubuntu — commands are similar on Fedora/Arch with minor package-manager differences).

> ⚠️ **Legal & ethical note:** Running a Tor hidden service is legal in most countries — it's the same technology used by news outlets (e.g. ProPublica), whistleblower platforms, and privacy-focused services. But the content you host must comply with the law wherever you and your users are. Don't host anything illegal.

---

## 1. Prerequisites

- A Linux machine (VPS or local) with root/sudo access
- Basic comfort with the terminal
- A web app/site already built (static HTML, or something served on `localhost`)

---

## 2. Install Tor

On Debian/Ubuntu:

```bash
sudo apt update
sudo apt install tor -y
```

Verify it installed:

```bash
tor --version
```

Start and enable the Tor service:

```bash
sudo systemctl start tor
sudo systemctl enable tor
sudo systemctl status tor
```

---

## 3. Install a Web Server

If you don't already have one, install Nginx (lightweight and easy):

```bash
sudo apt install nginx -y
```

By default Nginx serves files from `/var/www/html`. Test it locally:

```bash
curl http://127.0.0.1
```

You should see the default Nginx welcome page HTML.

Replace `/var/www/html/index.html` with your own site content when ready.

> **Important:** For a hidden service, your web server should only listen on `127.0.0.1` (localhost), **not** on a public IP. This keeps your site inaccessible except through Tor — which is the whole point of hosting anonymously.

To confirm Nginx listens only on localhost, check the config:

```bash
sudo nano /etc/nginx/sites-available/default
```

Look for the `listen` line and make sure it's bound to `127.0.0.1:80` rather than `0.0.0.0:80`:

```
server {
    listen 127.0.0.1:80;
    ...
}
```

Restart Nginx after any edits:

```bash
sudo systemctl restart nginx
```

---

## 4. Configure Tor to Create the Hidden Service

Edit the Tor config file:

```bash
sudo nano /etc/tor/torrc
```

Scroll to the bottom and add:

```
HiddenServiceDir /var/lib/tor/my_website/
HiddenServicePort 80 127.0.0.1:80
```

- `HiddenServiceDir` — where Tor stores your hidden service keys and hostname
- `HiddenServicePort` — maps the public .onion port (80) to your local web server port

Save and exit (`Ctrl+O`, `Enter`, `Ctrl+X` in nano).

Restart Tor to apply changes:

```bash
sudo systemctl restart tor
```

---

## 5. Get Your .onion Address

Tor auto-generates your address the first time it starts with the new config. View it:

```bash
sudo cat /var/lib/tor/my_website/hostname
```

You'll get something like:

```
abcdefghijklmnopqrstuvwxyz234567.onion
```

That's your website's permanent .onion address. Share this link with anyone who wants to visit — they'll need the **Tor Browser** to open it.

---

## 6. Test It

1. Download and open [Tor Browser](https://www.torproject.org/download/) (on any OS)
2. Paste your `.onion` address into the URL bar
3. Your site should load

---

## 7. Keep the Keys Safe

Inside `/var/lib/tor/my_website/` there's a file called `hs_ed25519_secret_key`. This private key **is your onion address's identity** — if someone steals it, they can impersonate your site; if you lose it, you lose that address permanently.

```bash
sudo cp -r /var/lib/tor/my_website /root/onion-backup
```

Store that backup somewhere safe and offline.

---

## 8. Optional: Improve Security & Anonymity

- **Don't run other services on the same box** that reveal your identity (no SSH banners with real names, no email tied to you, etc.)
- **Disable server status/version headers** in Nginx (`server_tokens off;` in `nginx.conf`)
- **Firewall rule:** block all inbound traffic except from localhost, since the site should never be reachable except through Tor:
  ```bash
  sudo ufw default deny incoming
  sudo ufw allow ssh
  sudo ufw enable
  ```
- **Never log visitor IPs** — Tor already strips these, but make sure your app doesn't try to capture them elsewhere
- Consider **Onion-Location** header if you also run a clearnet site, so Tor Browser users get auto-redirected to the onion version

---

## 9. Useful Commands Reference

| Task | Command |
|---|---|
| Start Tor | `sudo systemctl start tor` |
| Stop Tor | `sudo systemctl stop tor` |
| Restart Tor | `sudo systemctl restart tor` |
| View onion address | `sudo cat /var/lib/tor/my_website/hostname` |
| Edit Tor config | `sudo nano /etc/tor/torrc` |
| Check Nginx status | `sudo systemctl status nginx` |
| Test site locally | `curl http://127.0.0.1` |

---

## 10. Further Reading

- Official Tor Project docs: https://community.torproject.org/onion-services/
- Onion service setup guide: https://community.torproject.org/onion-services/setup/

---

That's it — a basic, working .onion hidden service on Linux. Start simple (static HTML), confirm it works over Tor, then layer on your actual application.

# 603technologies.com

Company website for 603 Technologies LLC. Plain static HTML and CSS, no third-party scripts, fonts or analytics.

- `src/partials/` shared base, header and footer (single source)
- `src/pages/` page bodies with a small metadata header
- `src/static/` copied as-is (CSS, self-hosted fonts, icons, OG image, robots.txt)
- `site/` build output, committed; nginx serves this directory

## Build and deploy

```
python3 build.py
git add -A && git commit -m "..." && git push
ssh root@138.197.20.97 "cd /opt/603technologies && git pull"
```

Then purge the Cloudflare cache for the zone. The nginx vhost is `/etc/nginx/sites-available/603technologies.com` on the server.

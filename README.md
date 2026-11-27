# zhorzhua.studio

One-page site of Zhorzhua Studio. Static: `index.html`, `icons/`, and image assets. No build.

- Visual direction: pure black background (`#000000`), matte glass cells, and letterpress text. The background is flat, with no texture or grain. Light stays warm inside the app cards; there is no global top lamp.
- Current light behavior: a quiet glow is clipped inside each glass cell; hover strengthens it on pointer devices, while on touch screens the cell nearest the middle of the screen gets the stronger internal light as the page scrolls.
- Outside the panel there is no glow or app-tinted response. The internal light uses no blur; the wall has no large CSS gradient that could introduce colour banding/posterization.
- The existing linen and grain assets are retained but are not displayed.
- Statuses are honest; `.store` button only with a real App Store URL.
- The shelf lists Oriel (since 7.11.2026, first on the shelf), Until (since 16.11.2026, second), Wallpaper House, Finance Three (since 30.09.2026), Hatob and Huelator as Out now. Wallpaper House uses the unchanged default icon from the WallpaperHouse app; the former Hueshu card is no longer shown.
- Footer: Support (`/support/`), Privacy (`/privacy/`, a list of every app policy; Finance Three and Wallpaper House live on this domain, Hatob and Huelator stay on zhorzhua.github.io, whose root is Hatob's Support URL — do not touch that repo's root), and the studio Instagram, TikTok, YouTube, Threads and Pinterest.
- `/oriel/`: product page with three frames, FAQ, Free and Plus, and the press kit (`oriel/press/`: icon, eight frames, fact sheet, ZIP); `/oriel/privacy.html` is Oriel's privacy policy, the App Store points at it. Store links carry `ct=site_oriel`.
- `/until/`: Until: Countdown Widgets, product page in the words of the live App Store page, five en-US App Store frames (winter set), the full help (it is the App Store Support URL, keep the help and the contact on it), fact sheet `until/press/until-facts.txt`; `/until/privacy.html` is the App Store privacy URL. Store links carry `pt=129263206&ct=site_until`. The subtitle on the page is seasonal: after 26.12 follow the evergreen App Store subtitle and frames
- `/blackfriday/`: Black Friday 2026 deals (Finance Three Plus year, Oriel Plus Forever, Oriel Plus year at 50% off), three Redeem buttons with the offer code redemption URLs (a custom offer code can't be typed into the App Store). A quiet line under the lede and a footer link lead to Wallpaper House (`ct=site_bf_wh`) for people coming from the wallpaper reels. Social posts, bios and Indie App Sales point here. Not in the site navigation until 27.11; there is no sitemap. `og.jpg` is rendered by `~/Projects/StudioInstagram/outreach/black-friday-2026/page/make_og.py`. The codes expire on 2.12 at 00:00 PT: take the page down or mark it over after that
- `/giveaway/`: Send YEAR = a year free, 17 to 30.11.2026 (Wallpaper House, Finance Three, Oriel); until 20.11 it was Repost = a year free, from 21.11 no repost: send or comment YEAR, the code comes by DM, a second link for a friend on request. Cards show `*-phone.jpg` (the post images without their Repost headline), `og.jpg` is the YEAR card. The apps open `/giveaway/?app=wh|ft|oriel`: that app moves first with How to get it open (Message us on Instagram, buttons to its live posts, three steps); without `app` all three are collapsed. `giveaway/status.json` is the switch the apps read at launch: set `"active": false` (all) or `apps.<id>.active` to false and push. GitHub Pages serves it as `application/json` with its fixed `Cache-Control: max-age=600` (no `_headers` on Pages), so a switch reaches the apps within about 10 minutes of the Pages build
- `/finance-three/`: product page in the words of the live App Store page (1.2.4 since 16.11.2026: daily budget, see what you can spend today), its first three App Store frames, FAQ and the press kit (`finance-three/press/`: icon, the six 1.2.4 en-US frames, fact sheet, ZIP; the older 1.2 frames stay in the folder for old letters). Store links carry `pt=129263206` and `ct=site_*`.
- Every visible text passes `~/.claude/skills/studio-outward-text/check_text.py` (no dashes, no periods at line ends); the hero headline keeps its period as typography.

Publish: GitHub Pages from `main` of `zhorzhua/zhorzhua.studio`, with `CNAME` set to `zhorzhua.studio` and DNS managed by Cloudflare.

Local look: `python3 -m http.server 8811` in this folder.

Rebuild the linen only when changing its design: `python3 scripts/generate_linen.py` (NumPy and Pillow). The generated PNG is checked in; the website has no runtime or build dependency on Python. Keep this texture at its fixed CSS size instead of stretching it to cover the viewport.

Share/meta: `og.jpg` (1200×630, rendered from the hero), `site-mark.svg`, `apple-touch-icon.png` and `favicon.png` (the studio monogram). Canonical and Open Graph URLs use `https://zhorzhua.studio/`.

Safari touch icon: `apple-touch-icon-180-v5.png`, explicitly declared at 180 x 180. Both it and the root fallback `apple-touch-icon.png` are opaque RGB PNGs with the background reaching every edge. When refreshing a previously saved icon, change the linked filename as well as its contents; saved favourites may retain their previous image until Safari refreshes it.

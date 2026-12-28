# Changelog

Every release of House costs, newest first. The image is `ghcr.io/jmerhar/house-cost`. Versions
follow semantic versioning: a major release needs something done by whoever runs it, and says
what under **Upgrading**. Before 1.0, a minor release may.

## 1.5.1 — 2026-12-28

### Changed

- Updated dependencies, among them jigkit 0.28 in the backend and the interface, Svelte 5.63
  and the Anthropic library 2.25.
- Where to pay is shown as a transfer slip: the beneficiary, the IBAN in a monospaced face and
  the amount, on a line of its own under each suggested payment and in the settlement form, with
  a button to copy the IBAN and another to copy the amount.

### Fixed

- The copy button for an invitation link says when nothing could be copied, as on a page not
  served over https, rather than showing "Copied".

## 1.5.0 — 2026-12-28

### Added

- Bank accounts: a household's members, or an administrator, can give the IBAN and account holder
  it is paid at. Balances shows it under each suggested payment to that household, and the
  settlement form under the household being paid, each with a button to copy the IBAN. An IBAN
  is checked as it is saved, and everyone else in the house is notified when one changes or is
  removed, unless they turn that notification off.

### Changed

- jigkit 0.25.1 (Python); the npm package stays at 0.21.0. Updated dependencies, among them
  FastAPI 0.168, Apprise 2.4 and the Anthropic library 2.22.

## 1.4.1 — 2026-12-05

### Fixed

- An invitation link's field fills its row, with the Copy button at its end, so more of the
  address shows than its first few characters.

## 1.4.0 — 2026-12-04

### Added

- Invitation links: an administrator can add someone without a password and send them a link to
  choose their own, or send anyone a link to choose a new one in place of a forgotten password.
  A link works once and for seven days, and can be cancelled; following a reset link logs the
  person out everywhere else.

## 1.3.1 — 2026-12-01

### Fixed

- A meter reading with no unit price, such as a water bill's, is shown without the "at … per unit"
  part, rather than with a dash in its place.

## 1.3.0 — 2026-12-01

### Added

- Bills from SMAS (Sintra's water, sanitation and waste service) are read in full: their parts
  as lines, the water billed in m³, the supply point and the meter, the period and the due date.

### Fixed

- Bills that print their due date without "de" ("Data limite pagamento") and their billing period
  under its label are read by the generic reader, as are dates written year first (2026.11.24).
- Amounts with four decimals, such as unit prices, are rounded to the cent rather than read as
  unreadable.

## 1.2.0 — 2026-11-02

### Changed

- Settings, the database, migrations, logins, sessions, passkeys and the interface's shared
  pieces now come from [jigkit](https://github.com/jmerhar/jigkit), with the same behaviour and
  the same stored data: nobody is logged out, and passkeys keep working.
- Every response carries security headers: no content-type sniffing, a same-origin referrer, and
  no framing by other sites.
- The login throttle and the passkey challenges waiting for an answer are bounded, so a flood of
  requests cannot grow the app's memory.
- On the account page, a passkey's error or "added" notice shows beside the passkey list.
- Updated dependencies, among them FastAPI 0.162, Pillow 13, Apprise 2.1 and the Anthropic
  library 2.3.

### Upgrading

- `ANTHROPIC_API_KEY` and `ANTHROPIC_API_KEY_FILE` together, or a key file that is empty, now
  stop the app at startup with a message saying so, rather than one quietly winning. Set one of
  them.

## 1.1.0 — 2026-10-27

### Added

- A supplier without services or documents, and a service without bills or documents, can be
  deleted from the Services page, after a confirmation. One still in use says what keeps it, and
  can be set aside by unticking "Active" instead.
- Notes show under each bill, document, supplier and service in their lists, with their line
  breaks, and are written in a box of several lines.

### Changed

- In lists, an item's date, amount and actions line up with its title rather than with the middle
  of its notes.

## 1.0.0 — 2026-10-27

### Added

- The app can be added to a phone's home screen and opens as an app of its own, named in the
  phone's language, with its own icon.
- Logging in with a fingerprint or face is easier to find: on a phone, tapping the username box
  offers it among the saved logins; on a device that has used it, a "Log in with fingerprint or
  face" button with a fingerprint comes first, and elsewhere it is a quiet link under the password;
  and after a password login on a device that can, the app offers to set it up in one tap.
- A new menu: the everyday pages (Balances, Bills, Settlements, Reports) and "More" for the rest,
  with an account menu for Account, Settings and Log out. On a computer it is one bar, lined up
  with the page; on a phone the pages are a tab bar along the bottom.
- The app's name can be set under Settings; it is shown in the menu, on the login page, in the
  browser tab and on a phone's home screen. Left empty, it is "House costs" in each language.
- A first bill sets things up: a bill from MEO or MEO Energia reads in full before the supplier is
  on file, saving it adds the supplier (with its NIF), and the form offers to add the service too,
  filled in from the bill (its references, end or renewal date, minimum term and how often it
  bills), then links the bill to it.
- Light and dark appearance can be chosen in the account menu, or left to follow the device; the
  choice is kept on each browser.
- The activity log shows each entry's kind of record as an icon, tinted for additions and
  deletions.
- Icons throughout, from Lucide: in the menu, and on the actions on every page (add, upload,
  attach, edit, delete, download and the like), so each kind of action looks the same everywhere.
- The footer shows the version installed and, for an image built by CI, the commit it was built
  from, linked to its source; `/api/health` reports it as `revision`.

### Changed

- The icon shows a euro sign.
- The administration page is called Settings, and its own settings section General.
- The services page says which name is the supplier, with its NIF, and lists its services under
  a Services heading.
- A form section's title sits inside its box rather than on its border.

### Fixed

- A MEO bill's period is filled in, from its items' dates, including items billed across New
  Year.
- The activity log no longer links to bills that have been deleted.
- Upgrading no longer loses data that points at people. Upgrading to 0.7.0 deleted every passkey
  and session (everyone was logged out) and removed the person from every activity-log entry,
  which then reads "Someone". Add passkeys again after upgrading from before 0.7.0.

## 0.8.0 — 2026-10-26

### Changed

- Clearer wording throughout, in English and Portuguese: balances say who "is settled up" and
  list "Suggested payments"; a household or category is deactivated with a "Deactivate" button
  that asks first, and shows an "Inactive" tag; households are reordered with "Move up"; bill
  items, minimum terms, usernames and error messages say what they mean and what to do next.
- Saving a bill says so, and says when its uploaded file could not be attached.
- Edit forms scroll into view when opened from far down a list; deleting a draft reconciliation
  asks first; empty lists say what to do.
- Notifications say when a contract renews rather than ends, and point to the contract when its
  notice period is not on file.

### Fixed

- The "Upload a bill" and "New bill" buttons line up, and file pickers can be reached from the
  keyboard.
- Drop-down lists have room for their arrow.
- The menu wraps on a phone instead of hiding its last items off-screen.
- The documents page's service filter offered "Anyone" for all services.

## 0.7.0 — 2026-10-26

### Changed

- **Upgrading:** notifications go to an email address and a phone number (Signal) instead of
  Apprise URLs. Set `NOTIFY_EMAIL_URL` and `NOTIFY_SIGNAL_URL` to the Apprise URLs to send
  through, without a recipient; a channel left unset is not offered. People enter their address
  and number on the account page, or an administrator does for them. Apprise URLs saved before
  are dropped.

## 0.6.1 — 2026-10-26

### Fixed

- A request's changes are saved before its response is sent. A browser that acted on the
  response at once, such as the first request after logging in, could find them not there yet
  and be refused as logged out.

## 0.6.0 — 2026-10-26

### Added

- Claude, optionally, with `ANTHROPIC_API_KEY` (or `ANTHROPIC_API_KEY_FILE`) and `CLAUDE_MODEL`:
  it reads the parts of a bill the app cannot, marked as read by Claude; proposes a contract's
  end date, renewal, lock-in, notice and billing interval, with a summary, for its service; and
  answers questions about a document, citing its pages. Files are sent to Anthropic's API only
  while a key is set.

## 0.5.0 — 2026-10-26

### Added

- Notifications through Apprise, set by each person on the account page: where to send them,
  which to get, and a test. A bill another household adds, a unit price that differs from the
  service's previous bill, a contract ending or a lock-in expiring in 30 and 7 days, and a
  regular bill a week overdue. Each comes in the person's language.
- A daily copy of the database in `data/backups`, from `BACKUP_TIME` (03:30), keeping
  `BACKUPS_KEPT` (14), timed by `TZ`.

### Fixed

- `COOKIE_SECURE`, `MAX_UPLOAD_BYTES` and `LOGIN_ATTEMPTS_PER_MINUTE` set in `.env` reach the
  container.

## 0.4.0 — 2026-10-26

### Added

- Reading a bill: upload its PDF or a photo and the bill form opens filled in with what it says,
  to be checked before saving. The invoice's fiscal QR code gives the date, number and total; the
  page gives the period, due date, consumption and contract dates, read by OCR where the PDF has
  no usable text. MEO Energia's and MEO's bills are read in full, others for what invoices share.
  A bill already entered is pointed out, and the service's contract dates can be updated from it.
- Consumption: electricity and water readings saved with each bill, and charted on the reports
  page.

## 0.3.0 — 2026-10-26

### Added

- Services and suppliers: what the house has with each supplier, with its references, when it
  ends or renews, its lock-in and notice period. A bill can name the service it is for.
- A document library for contracts, terms, the signed agreement and leaflets, searched by the
  text of their PDFs.

## 0.2.0 — 2026-10-26

### Added

- Passkeys: log in with a phone's or computer's fingerprint, face or screen lock instead of a
  password. Add them on the account page; set `PUBLIC_URL` so that passkeys made behind a reverse
  proxy belong to the address people use.

## 0.1.0 — 2026-10-26

### Added

- Bills split line by line by each category's rule in force on the bill's date, with the split
  fixed when the bill is saved.
- Households, people with their own logins, and categories with split rules from a date on,
  kept by an administrator.
- Balances, with the transfers that would settle everyone up, and settlements to record them.
- Files attached to bills and settlements: PDFs and photos.
- Reports by year, category and month, and a CSV export of every bill line.
- An activity log of every change and who made it.
- Optional annual reconciliation, off until an administrator turns it on.
- First-run setup in the browser, logins with sessions that last 90 days of use, and an
  interface in English and Portuguese.

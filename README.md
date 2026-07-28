# Ali Baba's Shawarma — Restaurant Performance Dashboard

An interactive Streamlit dashboard with a login screen and a built-in AI
business assistant, built from Uber Eats exports covering **Dec 2025 – Jul
2026** across 8 Toronto branches.

## 1. Login

Only two accounts are allowed in:

| Username           | Password |
|---------------------|----------|
| `wael atef`          | `0000`   |
| `mohamed el behiry`  | `0000`   |

(Username is not case-sensitive.)

## 2. Setup in Visual Studio Code

1. Open this folder in VS Code (`File > Open Folder...`).
2. Open a terminal in VS Code (`` Ctrl+` ``).
3. (Recommended) create a virtual environment:
   ```bash
   python -m venv venv
   # Windows:
   venv\Scripts\activate
   # macOS/Linux:
   source venv/bin/activate
   ```
4. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
5. **Set up the AI assistant's API key** (see section 3 below) before running,
   or the "🤖 AI assistant" tab will just show a setup reminder instead of
   answering questions.
6. Run the app:
   ```bash
   streamlit run app.py
   ```
7. Your browser will open automatically at `http://localhost:8501`. Log in with
   one of the two accounts above.

## 3. Setting up the AI assistant (OpenRouter)

The "🤖 AI assistant" tab is an AI-powered chatbot that can answer open
business questions ("which branch needs attention?", "why are ratings low
this week?", "what should I do about slow deliveries at Danforth?") grounded
in whatever data is currently selected in the sidebar filters. It talks to
[OpenRouter](https://openrouter.ai) — one API that can route to Gemini, GPT,
Claude, Llama, and other models, so you can swap the underlying model without
changing any code.

**Get a free/pay-as-you-go API key:** go to
<https://openrouter.ai/keys> and create one.

**Never put your API key directly in the code or commit it to GitHub.**
Instead:

- **Local development:** copy `.streamlit/secrets.toml.example` to
  `.streamlit/secrets.toml` (same folder) and paste your key in:
  ```toml
  OPENROUTER_API_KEY = "your-real-key-here"
  ```
  This file is already listed in `.gitignore`, so it will never be pushed to
  GitHub.
- **Streamlit Community Cloud:** open your app → **Settings → Secrets** and
  paste the same line there. No code change needed, no `secrets.toml` file
  needed on the server.

**Optional — choose a different model:** by default the app uses
`google/gemini-2.5-flash` via OpenRouter. To use a different model (e.g. a
GPT or Claude model), add this to the same secrets:
```toml
OPENROUTER_MODEL = "openai/gpt-4o-mini"
```
Browse available models and their OpenRouter IDs at
<https://openrouter.ai/models>.

> ⚠️ If you've ever pasted your API key into a chat, an email, or committed
> it to a public repo, treat it as compromised and generate a new one from
> the same [API keys page](https://openrouter.ai/keys) — old keys can be
> revoked from there too.

## 4. Theme

The dashboard uses one fixed dark theme (warm dark background, gold/green
accents) across every tab and chart — there's no light-mode toggle to keep
the sidebar simple.

## 5. Filters

The sidebar has **one shared set of filters** — Restaurant and Date range —
that applies to every tab at once. The **Restaurant filter now shows only the
branch name in full** (e.g. "Queen St E", "Danforth", "Bloor & Lansdowne")
instead of the full "Ali Baba's Shawarma (…)" string, and instead of getting
clipped to something like "Que…". Every export's spelling of a branch name —
even when one file says "Ali Baba's (Danforth)" and another says "Ali Baba's
Shawarma (danforth)" — is automatically collapsed onto the same branch, so
you'll never see the same physical location listed twice.

Each tab still has its own extra filters (fulfilment type/channel for
Ratings, order status/payment mode for Sales) tucked inside a collapsed
**⚙️ More filters** panel at the top of that tab. A **↺ Reset filters** button
clears everything back to defaults.

If you deselect every restaurant (or filter down to nothing), each tab shows
a clear "no data matches the current filters" message instead of breaking —
just pick at least one restaurant again to bring the charts back.

## 6. What's in each tab

- **⭐ Ratings** — KPI cards (total ratings, average rating, 5-star share,
  low-rating share, each with a **vs. previous period** delta badge),
  rating distribution, average rating per restaurant, rating trend over time.
- **💰 Sales / Payout** — KPI cards (total orders, total sales, total payout,
  avg order value, each with **vs. previous period** deltas), sales by
  restaurant, order status breakdown, daily sales trend.
- **🔗 Merged insights** — ratings joined to their matching sales record,
  showing the relationship between order value and rating, plus a table of
  low-rated (≤3★) orders worth investigating.
- **🕒 Rush hour** — order pressure by restaurant and time of day, based on
  each order's confirmed time. KPI cards for the busiest/quietest hour
  overall and the restaurant with the sharpest single-hour peak, a
  restaurant × hour heatmap, a total-orders-by-hour chart, and a table of
  each restaurant's peak hour.
- **🍽️ Menu items** — built from real item-level sales data (300 items across
  all 8 branches): most-ordered items and top items by revenue overall, a
  **best-selling item per branch** table, and a branch picker to drill into
  any location's top 10 items. Customer star ratings per item (a smaller,
  separate dataset) are shown as a secondary section below.
- **🚴 Delivery ops** — average prep time, total delivery time, courier wait
  time, and cancellation rate, broken down by branch and over time.
- **💵 Payout history** — payout batches per branch across your **full**
  available history (currently Dec 2025 – Jul 2026), a monthly trend line,
  and a color-graded branch-by-month payout table.
- **📈 Trends & compare** *(new)* — the most interactive tab:
  - Pick any metric (total sales, total payout, order count, avg rating) and
    see it plotted **month over month**, with a MoM % change table
    (color-coded green/red).
  - **Branch comparison**: pick any set of branches and see their monthly
    trend lines side by side on one chart, plus a ranked total table.
  - **🏆 Branch scorecard**: every selected branch gets a composite 0-100
    score blending sales, ratings, delivery speed, and cancellation rate
    (sortable table), plus an optional **radar chart** comparing up to 4
    branches' shapes side by side.
  - This tab ignores the sidebar date filter on purpose — it always uses your
    full available history so you can see the complete trajectory.
- **🔍 Order lookup** *(new, in the sidebar)* — type any Order ID and instantly
  see its matching rating, sales/payout, and delivery-ops records pulled up
  above the tabs, without digging through CSVs.
- **🤖 AI assistant** — an OpenRouter-powered chat assistant with a proper
  ChatGPT-style layout:
  - Input box pinned to the bottom of the screen.
  - **Color-coded bubbles** — your messages in gold, the assistant's in green
    — so it's instantly clear who said what.
  - **Animated typing dots** while the assistant is thinking, instead of a
    plain spinner.
  - **Multiple saved chats**: a left-hand rail lists every chat you've had,
    with **➕ New chat** to start fresh and 🗑️ to delete one. Chats save to
    disk automatically after every message (titled from your first message),
    so they're still there next time you open the app — each of the two
    logins keeps its own separate chat history.
  - **📎 Attach files**: upload a PDF, Word document (.docx), or CSV directly
    in the chat (under the "Attach files" expander). The assistant reads the
    file's real content — full text for PDF/Word, shape + columns + a data
    preview for CSV — and can answer questions about it or compare it
    against the dashboard's current data (e.g. "does this uploaded invoice
    match what the dashboard shows for that order?"). Attached files are
    saved with the chat, so they're still there when you come back. Very
    long files are truncated with a note, to keep each request reasonably
    sized.
  - Answers are grounded in whatever branches/dates are selected in the
    sidebar, including the month-over-month trends. See section 3 for setup.

Every tab lets you view and download the currently filtered data as CSV.

## 7. Adding / replacing data

Drop any number of monthly exports into `data/` using these filename
**prefixes** — the app auto-discovers and merges every file that matches, so
adding a new month is just "drop the file in and restart", no code changes:

| Filename prefix in `data/`  | What it should contain                     | Feeds |
|-------------------------------|-----------------------------------------------|-------|
| `ratings_*.csv`               | Customer ratings/reviews export                | Ratings, Merged insights |
| `sales_order_*.csv`           | "Payment details" (order-level) raw export     | Sales/Payout, Rush hour, Merged insights, Trends |
| `sales_items_*.csv`           | "Payment details — item level" raw export      | Menu items (revenue) |
| `payout_summary_*.csv`        | "Payout summary" raw export                    | Payout history, Trends |
| `menu_item_reviews*.csv`      | Item-level review export                       | Menu items |
| `order_history*.csv`          | Order-history / ops export                     | Delivery ops |

Example: to add August 2026, save the usual Uber Eats exports as
`data/sales_order_2026-08.csv`, `data/payout_summary_2026-08.csv`,
`data/ratings_2026-08.csv`, etc. — any suffix after the required prefix is
fine, it's just for your own organization.

Overlapping date windows are handled automatically: if two files both cover
the same order (e.g. a "Dec 15–Jan 15" export and a separate "Dec 1–31"
export), the app de-duplicates on order ID + date + amount so nothing gets
double-counted.

If a whole category of file is missing, its tab shows a friendly "no data
found" message instead of crashing, so you can build this up incrementally.

## 8. Data quality notes

While integrating your exports, I found and fixed several real issues:

- **April and May had no order-level export at all** — Uber Eats only gave
  you the item-level report for those two months, so Sales/Payout, Rush
  Hour, and the Trends tab's sales/order metrics were showing real gaps for
  April–May. Fixed by extracting the genuine order-level record that's
  embedded in the item-level export itself (each item's "parent" row has the
  real Order ID, date, status, and dollar totals — I was previously only
  reading the item-detail rows below it and discarding that parent row).
  This is real data already in your upload, not fabricated: the only field
  it's missing versus a proper order-level export is Payment Mode, which is
  honestly labeled "Unknown" rather than guessed. April and May now show up
  correctly everywhere — Sales/Payout, Rush Hour, Menu Items, Trends, and the
  Branch Scorecard.
- **A November 30, 2025 sighting explained**: two orders confirmed at
  11:53pm and 11:08pm on Nov 30 show up inside the "December" export. This
  is a genuine boundary quirk in Uber's own report window (not a bug here) —
  both are real orders and are correctly counted under their real date.
- **The item-level payment exports were being misread.** `sales_items_*.csv`
  files have a single header row, but the loader was written for the
  order-level files (`sales_order_*.csv`), which have an extra description
  row before the real header. Using the wrong skip pattern on the item-level
  files silently broke all "what sells" data — the Menu Items tab's revenue
  numbers effectively never worked before this fix. Corrected, and rebuilt
  into a proper `load_item_catalog()` covering **300 distinct items across
  all 8 branches over 8 months** — the Menu Items tab now shows real
  best-sellers per branch instead of a near-empty fallback.
- **Refunds were inflating order counts.** A refunded order appears in the
  raw Uber Eats export as *two* rows sharing the same Order ID — the
  original "Completed" row and a separate "Refund" row with a negative
  amount. Dollar totals were always correct (the negative refund nets the
  charge to zero), but a naive row count was counting each refunded order
  twice. **Total orders**, the rush-hour chart, and the AI assistant's order
  count now all count unique orders instead — you can see the flag yourself
  in the `Is refund line` column of the downloaded Sales CSV.
- **The AI assistant was reading the full dataset, not your filters.** It now
  builds its answers only from whatever branches/dates are currently
  selected in the sidebar, matching what you're actually looking at.
- **Trend lines were connecting straight across genuine data gaps** — e.g.
  April–May used to have no order-level export, so the old "Daily sales"
  chart drew a line straight through that gap as if sales had dipped, when
  really there was simply no data there (this is now moot for April/May
  specifically since the fix above filled them with real data, but the gap
  handling still protects against any future missing month). Every trend
  chart shows an honest visual break for a real data gap, while still
  filling in short (1-3 day) gaps with 0 for dollar/count metrics where a
  "no orders that day" reading is legitimate.
- **Month-over-month % change** could previously compare across a gap (e.g.
  January directly to May) as if it were one month's change. It's now left
  blank with a note whenever the two months being compared aren't actually
  consecutive.

Two very minor, non-blocking items you may notice and don't need action:
- A slightly larger number of orders now show `Payment Mode = "Unknown"` —
  this includes the pre-existing ~10 genuinely unlabeled rows PLUS every
  April/May order (since Payment Mode isn't part of the item-level export
  they're derived from). Left as-is rather than guessed.
- Menu item **review** coverage (star ratings per item) is still thin — that's
  a separate, smaller dataset from the item-*sales* data above, and is shown
  as its own clearly-labeled section at the bottom of the Menu Items tab.

## 9. Updating the live dashboard on GitHub / Streamlit Cloud

Your dashboard is connected to:
`https://github.com/fares-wael-atef/shawarma-dashboard.git`

Streamlit Community Cloud automatically redeploys your app whenever you push
new commits to that repo's default branch — you don't need to do anything on
the Streamlit side beyond pushing.

**If you already have the repo cloned locally:**
```bash
cd shawarma-dashboard
git pull                     # make sure you're up to date first
# copy/overwrite app.py, utils.py, chatbot.py, requirements.txt, README.md,
# .gitignore, and the data/ folder from this update into this folder
git add .
git commit -m "Add AI assistant, fix branch filter, add new data tabs"
git push
```

**If you don't have it cloned yet:**
```bash
git clone https://github.com/fares-wael-atef/shawarma-dashboard.git
cd shawarma-dashboard
# copy in the updated files from this project
git add .
git commit -m "Add AI assistant, fix branch filter, add new data tabs"
git push
```

**Set the OpenRouter secret on Streamlit Cloud (one-time, do this after your first push):**
1. Go to [share.streamlit.io](https://share.streamlit.io) → your app → **⋮ menu → Settings → Secrets**.
2. Paste:
   ```toml
   OPENROUTER_API_KEY = "your-real-key-here"
   ```
3. Save. The app restarts automatically and the AI assistant tab will start working.

That's it — Streamlit Cloud watches the GitHub repo and redeploys on every
push, usually within a minute or two. You can watch the deploy logs from the
"Manage app" panel in the bottom-right of your app on Streamlit Cloud.

## 10. Notes

- Login is a simple hardcoded check for two accounts. There is no password
  hashing/database — this is intended for local/internal use only, not a
  public-facing deployment.
- If you want additional accounts, add them to the `USERS` dictionary at the
  top of `app.py`.
- Text sizes (headers, labels, KPI numbers, chart fonts) are bumped up across
  the whole app for easier reading. If you'd like it even larger, edit the
  `font-size` values inside `inject_css()` in `app.py`.
- The AI assistant only ever sends a compact statistical summary of your
  filtered data to Gemini (averages, totals, a handful of sample comments) —
  never the full raw dataset — to keep responses fast and keep the amount of
  data leaving your machine to a minimum.

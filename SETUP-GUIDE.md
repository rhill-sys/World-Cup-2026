# Step-by-Step: Get Your World Cup Site Live on GitHub

No terminal commands. Just clicks. Should take about 5 minutes.

## Before you start

1. **Unzip the folder.** Double-click `world-cup-site.zip` so you have a regular folder called `world-cup-site` on your desktop.
2. **Have a GitHub account.** If you don't, go to [github.com](https://github.com), click **Sign up**, and create one. Free is fine.

## Step 1 — Create the repository

1. Go to [github.com](https://github.com) and sign in.
2. Click the **+** icon in the top-right corner → **New repository**.
3. Fill in:
   - **Repository name:** `world-cup-2026` (or whatever you want — this becomes part of your URL)
   - **Public** (must be Public for free GitHub Pages)
   - **Leave** "Add a README file" unchecked
   - **Leave** "Add .gitignore" as None
   - **Leave** "License" as None
4. Click the green **Create repository** button.

You'll land on an empty repo page with setup instructions. Ignore those — you're doing it the easy way.

## Step 2 — Upload the files

1. On that same empty repo page, find the link near the top that says **uploading an existing file**. Click it.
   - If you don't see it, click the **Add file** dropdown → **Upload files**.
2. **Open your `world-cup-site` folder** in Finder (Mac) or File Explorer (Windows).
3. **Select everything inside the folder** (Cmd-A on Mac, Ctrl-A on Windows) and **drag it all into the browser** where it says "Drag files here to add them to your repository."
   - Important: drag the *contents* of the folder, not the folder itself. You should see files like `index.html`, `README.md`, `data`, `scripts`, etc. show up in the upload list.
4. Scroll down. In the **Commit changes** box, leave the default message ("Add files via upload") or type your own.
5. Click the green **Commit changes** button.

GitHub now shows your files. You'll see `index.html`, `data/`, `scripts/`, `.github/`, and a few others.

> **If `.github/` is missing:** GitHub sometimes hides folders that start with a dot during drag-and-drop. If you don't see it, click **Add file → Upload files** again, navigate into the `.github/workflows` folder on your computer, and drag the `update-results.yml` file in. When committing, type `.github/workflows/update-results.yml` into the path bar at the top to recreate the folder structure.

## Step 3 — Turn on GitHub Pages

This is what makes your repo into a real website.

1. In your repo, click the **Settings** tab (top-right of the repo, with a gear icon).
2. In the left sidebar, click **Pages**.
3. Under **Build and deployment**:
   - **Source:** Deploy from a branch
   - **Branch:** select `main` from the dropdown, and `/ (root)` from the second dropdown
4. Click **Save**.

Within a minute, you'll see a green banner at the top of the Pages settings page that says **"Your site is live at https://YOUR-USERNAME.github.io/world-cup-2026/"** with a **Visit site** button.

Click it. You should see your World Cup schedule. It works.

## Step 4 — Let the auto-updater write back to your repo

The site is live, but you also want it to update itself with new scores. The updater is a "GitHub Action" that needs permission to commit changes.

1. Still in **Settings**, scroll down the left sidebar and click **Actions** → **General**.
2. Scroll down to **Workflow permissions**.
3. Select **Read and write permissions**.
4. Click **Save**.

## Step 5 — Test the updater

1. Click the **Actions** tab at the top of your repo.
2. If you see a banner asking to enable Actions, click **I understand my workflows, go ahead and enable them**.
3. In the left sidebar, click **Update World Cup results**.
4. On the right, click the **Run workflow** dropdown → **Run workflow**.
5. Wait about 30 seconds, then refresh the page. You should see a green checkmark next to the run.

Click into the run to see what it did. Before the tournament starts (June 11), the updater will report "0 events from ESPN" — that's correct. Once games kick off, you'll see it pull scores and commit them automatically.

## That's it.

Your site is live at `https://YOUR-USERNAME.github.io/world-cup-2026/` and will keep itself updated every 15 minutes during the tournament. Bookmark it. Share the URL.

---

## Common hiccups

**"My site shows a 404 page."**
Pages takes 1–2 minutes the first time. Refresh in a minute. If it's still broken after 5 minutes, go back to Settings → Pages and make sure the branch is set to `main` (not `master` or anything else).

**"My site shows the README instead of the schedule."**
GitHub is probably treating the README as your homepage. Make sure `index.html` is in the root of your repo (not inside any folder). Click the **Code** tab — you should see `index.html` in the file list at the top level.

**"The Action failed."**
Click into the failed run, then into the failed step, and read the error. The most common cause is the "Read and write permissions" setting from Step 4 not being saved. Double-check that.

**"I want to change something."**
Edit any file directly on GitHub: click the file → click the pencil icon → make your edits → scroll down → click **Commit changes**. The site rebuilds within a minute.

**"I want to use my own domain (like worldcup.myname.com)."**
In Settings → Pages, type your domain into the **Custom domain** box. Then you'll need to add a DNS record at your domain registrar — GitHub shows you exactly what record to add.

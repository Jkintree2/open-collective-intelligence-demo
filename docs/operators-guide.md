# Open Collective Intelligence: the operator's guide

This guide is for the person who runs the site. It covers the everyday jobs, the few emails that need you, and what to do when something stops. You do not need to write any code to follow it.

## What the site is

The site is a closed test of a shared database. A small group of people write short statements about issues they care about. A language model suggests the issue, the claim, any evidence and any solution in each statement. The writer checks and corrects that, then posts it. Every post joins one database that everyone taking part can read.

The site lives in three places, all in your name:

* **GitHub** keeps the code.
* **Render** runs the website and gives it its address.
* **Neo4j Aura** keeps the database itself, like a notebook.

A fourth company, **DeepSeek**, runs the language model. You pay it a few cents as statements are read.

## Letting someone in

Everyone taking part has their own account and their own password. Nobody can sign themselves up: someone already taking part enters them. That way every account can be traced to the person who vouched for it, and each person has one account.

### Entering a person

Only enter someone who has already agreed to take part.

1. Sign in and click **Enter a person** at the top of the page.
2. Fill in their name, email address and country, and their postal code if you have it (it is optional), and choose how you know them: family, neighbor, friend, work, school, health or organization.
3. Tick **This person has agreed to be entered**, then press **Enter and send the invitation**.

The site emails them from your Gmail address. The email thanks them for taking part, says who entered them and holds a link to accept. The link works once, for 14 days. Invitations sometimes land in the spam or junk folder, so the page reminds whoever enters someone to tell them to look there.

Under the form you see everyone you have entered and whether they have joined. If the email did not go, or the link has expired, press **Send the invitation again**. A fresh link goes out and the earlier one stops working. If an email address was mistyped, press **Withdraw** and enter the person again. Withdraw only works for someone who has not accepted yet.

Everyone who joins can enter other people in the same way, and you can see every account in the back room.

### Accepting an invitation

The new person opens the link and sees who entered them and the details that were entered. They can correct their own name, country and postal code; the postal code is optional. How they know the person who entered them stays as it was entered. They choose a password of at least 10 characters. Their phone or browser may offer a strong password and remember it, which is the easiest way. Then they are signed in.

If the link has expired, they can ask for a new one, or use **Forgot your password?** on the sign in page with the address they were entered with. That sends them a fresh invitation.

### Signing in and passwords

People sign in with their email address and password, and stay signed in on that phone or computer for thirty days.

* **Forgot your password?** on the sign in page emails a link to choose a new password. The link works once, for one hour. The page says the same thing whatever address is typed, so it never tells a stranger who is taking part.
* **My account**, at the top of the page, is where people sign out (right under the heading), change their name, country and postal code at any time, and change their password. Posts they already made keep the name they were posted with. Changing the password signs them out on every other phone or computer.
* **Change my email**, also on My account, takes the new address and the current password. The site sends a link to the new address and a short note to the old one; nothing changes until the link is opened, within 24 hours. Until then the person signs in with their old address. An address that belongs to another account, now or before, is never used, and the page says the same thing either way. Every earlier address stays on the account's record with the date it stopped being used, and the back room lists them under People, so each address can only ever point at one person. This part is switched on in Render, under Environment, as `EMAIL_CHANGE_ENABLED` set to true; until then My account has no Change my email form.
* **My statements**, its own link at the top of the page between Enter a person and My account, lists everything that person has posted, newest first, including posts made anonymously, with **Edit** and **Delete** beside each. Only they see this list. Fifty show at first, and **Show more** brings the next fifty.

No password is ever sent by email, and nobody, you included, can see anyone's password.

### People from the test weeks

People who took part with the passphrase keep their earlier posts, approvals and oppositions, under the names they typed then. To take part again they need an account: enter them like anyone else. Their earlier posts stay as they are and are not moved to the new account.

## The site name and the sentence at the top

The site name lives in Render, not in the code.

1. Sign in to Render and open your service.
2. Click **Environment**.
3. Edit `SITE_NAME`.
4. Click **Save**. Render restarts the site. This takes a few minutes.

Since 2 November 2026 the sentence at the top of the Write page is part of the site itself. To change it, contact whoever helps you with the site. `SITE_SENTENCE` in the same list is no longer read. Leave it where it is.

The passphrase from the test weeks, `DEMO_PASSPHRASE`, no longer lets anyone in. Leave it where it is. If accounts ever had to be switched off in a hurry, changing `ACCOUNTS_ENABLED` to false in the same place brings the passphrase page back, and nothing in the database is lost. Then tell whoever helps you with the site.

## The back room

The back room is where you look after the database. Add `/admin` to the end of the site address. Your browser asks for a username and a password. Type any username. The password is your back room password (see "Where the back room password is"). It is not the password of your own account. Keep both to yourself.

The page shows how many records and connections there are, the last problem the language model reported, the last email that could not be sent, everyone with an account, and the latest fifty posts. The two problem lines clear themselves when the site restarts.

**Download a copy** saves the whole database to your computer as one file. Do this often, and always before a reset. Keep the file somewhere private, because it holds everything people wrote.

**Reload seed** adds back any of the starting statements that are missing. It does not remove anything.

**Reset to seed** clears every post and puts back only the starting statements. Accounts, and who entered whom, stay, so nobody is locked out. The list of changes to the issues is cleared too. Download a copy first. You have to type RESET to confirm.

**Delete** next to a post removes that statement and the claims, citations, proposals and evidence links it created. An issue, solution or piece of evidence goes too, but only when that post touched it, it is not a starting item, and nothing else is linked to it. People and starting items always stay. Links between solutions and issues, approvals, oppositions and the way issues sit inside each other also stay, even when they began with the deleted post.

A developer can put a downloaded copy back into an empty database. There is no button for that yet. A copy never holds passwords, so after a copy is put back everyone chooses a new password with **Forgot your password?**.

### People

Every account is listed with its email address, who entered it (with that person's email address, since two people can share a name) and how they know each other, the date it was entered, and where it stands: joined, invited but not accepted yet, invitation expired, or switched off. Your own account says **first account** in their place, because nobody entered you.

Next to each person are the buttons that fit:

* **Send the invitation again**, for someone who has not accepted. A fresh link goes out and the earlier one stops working.
* **Send a password link**, for someone who has joined and cannot get in. They get the same email as from "Forgot your password?".
* **Withdraw**, for someone who has not accepted. The page asks first. Their entry and their link are removed.
* **Switch off**, for someone who has joined. The page asks first. They can no longer sign in, and their posts, approvals and oppositions stay. **Switch on** lets them back in. Your own account cannot be switched off.

If one of these emails does not go, the page says so. Try again in a minute. One person can be sent only a few emails an hour, so nobody's inbox fills up by mistake.

### Readings changed by their writers

Under the language model line, **Readings changed by their writers** lists each post where the writer changed what the language model found before posting, newest first, with what was taken out and what was added. Each one is looked at, and a misreading is added to the tests the reading is checked against. Posts written before this list began are worked out from the database as it is now, so an issue renamed or merged since then can show up there too. The form's own help shows up as well, such as the issue of the page the writer came from, or the side a link was found to take.

### Sending email

The **Sending email** line reads "No problems recorded." while all is well. If it shows a date, the last email could not be sent. Try once more. If it keeps happening, Google has most likely withdrawn the permission to send from your Gmail. See "Sending email from your Gmail" below.

## Where the back room password is

Render made the password for you when the site was set up. To see it:

1. Sign in to Render and open your service.
2. Click **Environment**.
3. Find `ADMIN_TOKEN` and click the eye icon to show it.

You can copy it into your password manager. If you ever change it in Render, the old one stops working after the site restarts.

## Adding a starting statement

There is no separate list to edit. To add a statement you want everyone to see, post it on the site under your own name, like any tester.

## Tidying the issues

Only your account can tidy the list of issues. At the foot of each issue page you see **Tidy this issue**:

* **Rename** changes the issue's name. If another issue already has that name, the page suggests a merge instead.
* **Make it a top level issue** shows on an issue that is still part of another one, such as a starting issue or one from an older copy. Since 2 November 2026 the site makes no sub-issues: a reason someone gives is recorded as evidence for or against the issue or solution it is about.
* **Merge** starts from the issue you want to keep. Open that issue's page and choose the other one under **Merge this issue with**. Everything from the other issue, its claims, solutions, evidence and the issues that are part of it, moves to the one you kept, and the other is removed. The page asks first, naming the issue it keeps, because a merge cannot be undone.

Every rename, move and merge is listed, newest first, on **Changes to the issues**, linked at the foot of the Issues page. Everyone taking part can read it, so tidying always happens in the open. After a merge, older posts show the issue they now belong to; their own words are not changed.

## The first visit after a quiet spell

The site runs on Render's Starter plan, which keeps it running all the time, so the first page after a quiet spell answers as quickly as any other. On Render's free plan the site would sleep after about fifteen minutes with no visitors, and the first page after that could take up to a minute. See "What costs money" below.

## When the page says the database is asleep

If the notebook at Neo4j Aura has nobody using it for three days, Aura pauses it. The site then shows a page that says the database is asleep.

To wake it:

1. Sign in to the Neo4j Aura console with your Google account.
2. Find your instance. It will say Paused.
3. Press the **Play** button.
4. Wait a few minutes, then reload the site.

**Never leave it paused for thirty days.** Aura deletes a free instance that has been paused that long, together with everything in it. If you get an email about a pause, wake the instance within a day or two.

## Emails that need you

A few kinds of email need action. Always sign in by typing the company's address into your browser yourself, rather than clicking a link in the email. That way a fake email cannot trick you.

* **From Neo4j, about a paused instance or a planned deletion.** Wake the instance as described above.
* **From UptimeRobot, saying the site is down.** Open the site yourself. If it loads, the break was short and you can ignore the alert. If it shows the "asleep" page, wake the database. If it shows an error for more than ten minutes, contact whoever helps you with the site.
* **From Google, saying an app can now send email for you, or that its access was removed.** One arrives right after the setup call; that one is expected. If one arrives at any other time and you did nothing, ask whoever helps you with the site.

Emails that need nothing from you: receipts from DeepSeek, notices from Render that the site was deployed, newsletters from any of the four companies, and a later UptimeRobot email saying the site is up again. Replies from people you entered are ordinary emails to you.

## When reading stops

If "Read my statement" stops filling in the form, testers can still fill it in by hand and post. Nothing is lost. To get reading working again:

1. **Check your DeepSeek balance first.** Sign in to the DeepSeek platform. If the balance is at or near zero, add a few dollars.
2. **Then look at the language model line in the back room.** It shows the last problem DeepSeek reported. A problem with the key or the balance shows there.
3. If you made a new DeepSeek key, put it in Render under Environment as `LLM_API_KEY` and save.

## Sending email from your Gmail

Invitations and password links go out from your own Gmail address, so people can simply reply to you. Each one also appears in your Sent folder. The site can do this because you gave Google a permission once, on the setup call. That permission lets the site send email as you. It cannot read, change or delete anything in your mailbox. Gmail allows a few hundred emails a day, far more than the site needs.

The permission stops working if:

* you change your Google password, because Google then withdraws it for safety;
* you remove it yourself (see below);
* no email at all is sent for six months.

Nothing is lost when that happens, and the site keeps working, but invitations and password links stop going out. Anyone entering a person is told the invitation did not go, and the **Sending email** line in the back room shows a date. To put it right, ask whoever helps you with the site for a short call to give the permission again. It takes about ten minutes. Afterwards, press **Send the invitation again** for anyone still waiting.

To remove the permission yourself, for example when the test ends:

1. Go to myaccount.google.com and sign in.
2. Click **Security**, then open the list of apps that have access to your account ("Your connections to third-party apps and services").
3. Choose Open Collective Intelligence, the name given to the app on the setup call, and remove its access.

## Before you widen the circle

The site was built for a small, trusted group. Before you let many more people in, keep these points in mind:

* It is a closed test. Nobody gets in without an account, and every account is entered by someone already taking part, who vouches for them.
* DeepSeek, an outside company, reads every statement that goes through "Read my statement". People should not write anything they would not want a company to store.
* Each post is credited to the name on the account. Entering someone vouches for them, but names are not checked against anything, so the database cannot prove that every account is a different person.
* "Post anonymously" hides the name from other people, but the post still belongs to its account. The copies you download from the back room show whose post it is, so keep those copies private.
* The address ends in onrender.com. It works, but it is not your own web address yet.

## What costs money

About 7 US dollars a month for Render, and a few cents for DeepSeek.

* **Render**: the site is on the Starter plan, about 7 US dollars a month, which keeps it running all the time. The free plan costs nothing, but the site then sleeps after a quiet spell and the first page after one is slow. You can change the plan on the service page in Render at any time.
* **DeepSeek** costs a few cents for a busy week. You pay in advance by adding credit. Reading the page behind a link costs about a tenth of a US cent each time, about one US dollar per thousand links; a link already read is not read again until the site restarts. When DeepSeek's own page reader is asked to try a page, that adds 75 US cents per thousand pages it manages to read. Asking the database costs at most about half a US cent a question, and a follow-up question about a third of a cent a statement; see "Talking to the database".
* **Neo4j Aura** is free. Never upgrade to Aura Professional for this site. It is far more than a test needs and it costs real money every month.
* **UptimeRobot** and **GitHub** are free.

## If the database is ever lost

If Aura deletes your instance, the site shows an error and your database is gone from Aura. The last copy you downloaded is what you can get back. This is why regular copies matter.

1. In the Aura console, create a new free instance. Download the credentials file straight away, because the password is shown only once.
2. In Render, under Environment, fill in `NEO4J_URI`, `NEO4J_PASSWORD` and `NEO4J_DATABASE` from that file. The database name is the instance id, a short code, not the word neo4j. Save.
3. Ask whoever helps you with the site to put your last downloaded copy into the new, empty instance. They need the file and about ten minutes. A copy holds no passwords, so afterwards everyone, you included, chooses a new password with **Forgot your password?**.
4. If you have no copy, the accounts are gone too. Ask whoever helps you to make your first account again, as on the setup call. Then open the back room, press **Reload seed** to start again from the starting statements, and enter people again.

## When you add a link

A piece of evidence can carry a link to a web page. A link with nothing written beside it is still kept as evidence, named after the link itself (for example "Reuters.com/world/europe"); the writer can type a better name in its place. When the form opens, the site reads the page behind each link and says, under that link, what it found:

* "Agrees", "Partly agrees" or "Contradicts", followed by the writer's own sentence about the page ("You wrote") and the sentence from the page the reading rests on ("The page says"), one under the other;
* "The page does not clearly say either way", followed by one sentence on why;
* "Could not open this page";
* "This kind of link cannot be read yet".

The page is read against what the writer says it shows, not only against the issue or solution. A writer who copies or puts in their own words what the page says gets "Agrees". A writer who goes further than the page, for example "proves" where the page says "suggests", or "became law" where it says "led to government action", gets "Partly agrees", and one more sentence names what the page does not say. "Partly agrees" sets the form to supports, and counts as agreeing on the issue page. When the page backs none of what the writer says, the form says "does not clearly say either way". A slow page can take up to a minute; after ten seconds the form says "Still reading. A slow page can take up to a minute."

Under a page it could read, one more line says what kind of page it is, when it was written and whether it is a primary source, for example "A news report from March 2024. Secondary source." When the page names where its facts come from, such as the studies or data it relies on, the line ends with "Names its sources." The supports or refutes choice is set from the reading only while the writer has not touched it. **The writer always decides.** If they choose differently, the form says that is fine and that others will see both. Nothing is ever blocked or removed because of a reading, and Post never waits for one. The page may also mention other issues, solutions or evidence; up to three of each appear under **The page also mentions**, unticked, and ticking one adds it to the form.

**When the page and the statement take opposite sides** (your question of issue 29): if the page is read as "Agrees" and the writer chose refutes, or as "Contradicts" and the writer chose supports, the post now adds both. The page goes in on the side it was read as taking, and the writer's own statement about it goes in as a second piece of evidence, with no link, on the writer's side. The form says so under the row, for example "The page supports this and your statement refutes it, so both will be added, each on its own side.", and **What this will add** lists both lines. The statement is named with the writer's own sentence about the page when the reading found one, otherwise "Statement on" and the page's name. A writer who wants only the page chooses the page's side. "Partly agrees" and a page that does not clearly say either way stay as one piece on the writer's side. On the issue page the statement reads "The writer's own words about" the page, and it is never counted as another source saying the same or disagreeing. Editing the post shows the one row again and saves the same two pieces; deleting it removes both. The wording waits for your yes.

Some pages cannot be read well:

* A page that is mostly menus and links, like the starting statements' United Nations document page, says "does not clearly say either way", because there is almost no text on it.
* Some news sites, Reuters among them, turn away anything that is not a person in a browser. Their pages say "Could not open this page". When that happens the site asks DeepSeek's own page reader to try instead, which sometimes works. To stop it asking, add `DEEPSEEK_FETCH` with the value `0` in Render under Environment and save; those pages then simply say "Could not open this page".
* Vimeo and TikTok videos, YouTube channels and playlists, and files that are neither web pages nor PDFs (Word documents, pictures), say "This kind of link cannot be read yet".
* A PDF that is only pictures of pages, as a scanned document is, says "This PDF has no text that can be read".

In each case the form works as before and the writer chooses supports or refutes themselves.

**PDFs** are read like pages: a report, a study or a government document behind a link is read for the sentence the writer's claim rests on, and its date is the one the PDF gives for itself. Only the first 40 pages are read, and a PDF over 15 MB says "Could not open this page", as a very slow one does. A link to a paper on arXiv (arxiv.org/abs/...) reads the paper's summary page first; when that does not settle it, or only partly agrees, the whole paper is read too, which can take a little longer. A summary leaves out detail, so the paper's own sentence is shown when it finds one. Such a paper is always described as a primary research paper.

**YouTube videos** are read from their own captions, the words YouTube shows under a video. While it reads, the form says "Reading the video…", and the result is one of the same lines as for a page. The video's sentence says where it is, for example "The video says at 4:12", so anyone can go to that moment. Under it, the line names what the channel is ("A news video", "An organisation's video" or "A video") and the day the video was put up. Reading captions is best effort: YouTube has no official way for another site to read them, and it often turns away sites run from large data centres, as this one is. When the captions cannot be read, the form says "Could not read this video's captions. Paste the transcript below and it will be read." with a box and a button, **Read the transcript**. On YouTube, the transcript is under the video's description, behind "Show transcript"; copying it with its times lets the form say where the sentence is. The pasted words are read exactly as a page is, and are never kept: only the reading is. Because such a reading rests on what the writer pasted, its line ends "Read from a transcript the writer pasted.", on the form and on the issue page, where its sentence reads "The transcript says".

A piece of evidence with no link says "No source given." under it, on the form and on the issue page. Under that line is a tick box, **From my own experience**. A writer who ticks it is saying the evidence is something they saw or lived through; the line then reads "From personal experience." instead, on the form and on the issue page. Nothing is read or checked for it, and the box goes away when a link is typed.

On the issue page, each piece of evidence then carries one line in plain words: the kind of page and its date, "More than five years old." when it is, primary or secondary, and how many other pieces of evidence on the same issue or solution say the same or disagree. For a reference work such as Wikipedia, the date is when the page was last updated. Anything not known is left out. Under that line, each statement's reading of the page is shown in the same words as on the form: "Agrees", "Partly agrees" or "Contradicts", then what the statement says and what the page says, side by side, and for "Partly agrees" what the page does not say. When the writer kept "supports" but the page was read as contradicting it, everyone sees "The page was read as contradicting this." (and under "Refuted by", "The page was read as agreeing with this."). Five years is easy to change; ask whoever helps you with the site.

Reading links is switched on in Render, under Environment, as `EVIDENCE_CHECK_ENABLED` set to true. To switch it off, set it to false and save. The form and the issue page then look as they did before, and nothing in the database is lost.

## Dictation

If your browser offers Dictate, press it and speak. The button says "Listening… press to stop". Press it again to stop, then check and edit the text before reading or posting it. If Dictate is missing or does not work, type the statement instead.

## A few things testers may notice

Each issue page has a row of buttons under its name: **Sub-issues** (only on an issue that still has some), **Solutions** and **Evidence** with how many each holds, **Ask**, **Posts**, and **Tidy** for you. Each one jumps to that part of the page, so nothing on a long page is missed.

The site asks each person to wait twenty seconds between posts, so nobody can flood the database. A tester who posts twice quickly sees a short message asking them to wait a moment.

The Write page is kept simple: the introduction, the box for writing or dictating, **Post anonymously**, and **Read my statement**, with the recent statements below. **Read my statement** always opens the form: when the language model is slow or down, the form opens empty and the tester fills it in by hand. Everything in the form can be changed before posting.

Names for issues, claims, evidence and solutions can be up to three hundred characters. A long one wraps onto more lines rather than being cut off. If a tester's long name was shortened to fit, the form says so and they can edit it.

On an issue page, each solution has an **Approve** and an **Oppose** button. Each person holds one position on each solution: pressing the other button switches it, and pressing the same button again withdraws it. Solutions are listed by approvals minus oppositions.

Each proposed solution and each piece of evidence has a page of its own. Its name on an issue page opens it, and so do the solution and evidence buttons under a statement, search results on the Issues page, My statements and the sources under an answer. A solution's page shows the issues it was proposed for, who proposed it, its approvals and oppositions with the **Approve** and **Oppose** buttons, its evidence and the posts about it. An evidence page shows its source, who submitted it, how its page was read, what it supports or refutes, and the posts about it; on an issue page the **source** link beside each piece of evidence still opens the page it cites. Each of these pages starts with **Write about this solution** or **Write about this evidence**, and whatever is written from there attaches to that solution or piece of evidence, just as **Write about this issue** works for an issue. With asking switched on, each page also has its own box, **Ask about this solution** or **Ask about this evidence**, answered from the posts about it.

People can **Edit** or **Delete** their own posts, and nobody else's. Editing a post changes only what that post says. While editing, a person can switch the post between their name and Anonymous at any time, either way; people who saw it before may remember who wrote it. To rename an issue, use **Tidy this issue** at the foot of the issue page. An edited post says "edited". Deleting a post removes what it claimed, proposed and cited, unless something else still uses it. Its approvals and oppositions stay; they are changed with the buttons on the issue page.

The Issues page has a search box. It finds issues, solutions, evidence and posts that hold every word typed, or words that start with it. Searching by meaning comes in a later phase.

## Two checks after the October changes

Two things can only be seen from your side, in Render and in the back room. Neither is urgent.

1. **What the site could read.** Sign in to Render, open your service and choose **Logs**. Search for `"reader"`. A line with `"reader": "youtube"` says whether YouTube let the site read a video's captions: `ok` when it did, `refused` when it turned the site away and the writer was asked to paste the transcript. A line with `"reader": "deepseek"` is a page the site could not open itself, so DeepSeek's own page reader tried instead; if Wikipedia links show up there often, tell whoever helps you with the site.
2. **A copy of the database.** In the back room, press **Download a copy** once. It should save one file, as before. If it says there was a problem instead, tell whoever helps you with the site.

## Talking to the database

Four parts let people ask the database questions, make their statements clearer as they write, say which place a statement is about, and read how the site works. Each part has its own switch in Render and stays off until you switch it on. Until then the site looks exactly as it did before.

To switch a part on:

1. Sign in to Render and open your service.
2. Click **Environment**.
3. Add the switch below with the value `true`, then click **Save**. Render restarts the site. This takes a few minutes.

To switch a part off again, set its value to false and save. The site then looks as it did before, and nothing in the database is lost.

* `ABOUT_ENABLED` shows the **About** page, last in the menu at the top of the page.
* `PLACES_ENABLED` shows the **Place** row on the form, the place under each post, and **Near** on the Issues page.
* `FOLLOW_UPS_ENABLED` shows follow-up questions on the form.
* `ASK_ENABLED` shows **Ask** in the menu, after Issues, and a box on every issue page.

About and places cost nothing to run, so they are a good first pair. With everything on, the menu reads Write, Issues, Ask, Enter a person, My statements, My account, About.

### The About page

The About page says what the site is for, how statements are read and questions answered, which language model is used and its version, what is sent to it (never an email address, a password, or an account's country or postal code), the software, and where the site runs. Then it shows the three guiding documents in full: your statement of purpose, the Universal Declaration of Human Rights and the Earth Charter. Anyone can open it, signed in or not, because it holds nothing from the database.

The language model is given the same three documents, word for word, at the start of its instructions each time it reads a statement, answers a question or suggests a follow-up question. They guide it; they are not a test that posts must pass. They live on GitHub as three plain text files, `app/guiding/purpose.txt`, `app/guiding/udhr.txt` and `app/guiding/earth_charter.txt`. Edit one there and the page and the instructions change together. After an edit, tell whoever helps you with the site, because one of the site's own checks holds a fingerprint of those words and needs the new one. The Declaration keeps the line breaks it has in its file, so on a wide screen some of its lines end early.

The sign in page links to it (**About this site**), so someone without an invitation can read about the site before asking you for one.

**After switching it on:** open the site address with `/about` at the end, signed out. Check that **The language model** names DeepSeek and a version, and that the three documents are there in full. If it says "No language model is set up at the moment", the DeepSeek key is missing in Render.

### Places and Near

The form gains a **Place** row before Post: a list of countries, whose first choice is "Not about one place", and "Town or area, optional". The writer chooses the place: whatever the row shows when Post is pressed is what is saved, and postal codes are never used. Every new statement starts at "Not about one place", under the writer's name or anonymous. An anonymous one adds a reminder that a town can tell others who wrote it. The place can be changed when the post is edited.

A post with a place says so under it, for example "In St. Louis, United States" or "In Germany", in the recent statements, on issue pages, in search and on My statements. On the Issues page, **Near** takes a country, a town or area if wanted, and **Show**. It lists the issues that have posts placed there: the same town or area when one is typed (St. Louis and st louis count as the same), otherwise the same country. There are no distances and no maps. Posts written before places were switched on have no place, so Near finds only newer posts at first.

Places cost nothing on the language model.

**After switching it on:** write a statement, choose a country and type a town, and post. Check that the post shows the town and country under it, and that **Near** on the Issues page, with that town, lists its issue.

**Filling in the place for the writer** has its own switch, `PLACE_PREFILL_ENABLED`, and works only while `PLACES_ENABLED` is on. With it on, when the form opens for a new statement, the Place row fills itself in from earlier statements about the same issue, anyone's, and a line under it says so. The writer can change it, and Post sends whatever the row shows. A place is filled in only when more than half of the issue's statements have a place and all of those name the same country; the town comes too only when they all name the same town. So an issue like Blu City Condominiums, placed in St. Louis each time, fills in St. Louis, United States, while Climate change, with one statement in twenty placed at a hail storm, stays at "Not about one place". The same goes for a piece of evidence already in the database, found by its link or its name: when earlier statements about that evidence agree on a place, that place is filled in, ahead of the issue's, so a second statement about the hail storm in Wichita starts at Wichita. An anonymous statement gets the country only, never the town. A post being edited keeps its own place. It costs nothing on the language model.

**After switching it on:** post three statements about one issue, each placed in the same town, then start a fourth about that issue. Check that the row fills in that town and country and says it was filled in from earlier statements about this issue.

**Reading the place from the statement** has its own switch, `PLACE_READING_ENABLED`, and also works only while `PLACES_ENABLED` is on. With it on, when a statement itself says where something is or happened, such as a hail storm in Wichita, Kansas, the Place row fills in that place a moment after the form opens, and a line under the row says it was read from the statement. The writer sees it and can change it before posting, and nothing is saved until they press Post. The place is asked for in a small request of its own to the language model, after Read my statement has answered, even when it found nothing to fill the form in with, so the reading of the statement itself is exactly what it is with the switch off. Only the statement's text is sent, the same text the reading already sends, with no name. A statement that names no place, a place only in the writer's description of themselves ("As an American"), or a town with no country, state or region gets no suggestion. The statement's own place comes before the place of earlier statements. If the language model is slow or does not answer, the row simply stays as it was.

It costs a little: one short request for each statement read, far less than a follow-up question, well under a tenth of a US cent, because its instructions are about a twentieth as long. It has its own limits, which never use up anyone's readings: 10 in ten minutes for one person, and 300 a day for the whole site. The counts start again when the site restarts.

**After switching it on:** write a statement that names a town and its country, such as a hail storm in Wichita, Kansas, in the United States, and press **Read my statement**. Check that the row shows Wichita, United States and says it was read from your statement, then change the country and check that your choice stays.

### Follow-up questions

Once the form has opened, a new issue, solution or piece of evidence (never one already in the database) may get one short question under it, such as "When did this happen?", with a box for the answer, **Add to my statement** and **Skip**. A form gets at most three. A piece of evidence with no link and no **From my own experience** tick always gets "Where did you read or hear this?"; that one needs no language model, so it shows even when DeepSeek is not set up.

**An answer becomes part of the public statement.** **Add to my statement** adds the question and the answer as one line at the end of the statement ("When did this happen? In 2023."), so everyone who reads the post sees it, and search, editing, asking and the copies you download all carry it. When the post is anonymous, so is the answer. The form says this beside the button. A question never holds back Post, and **Skip** removes it.

**Cost:** each form with something new on it makes one small extra request to the language model, about a third of a US cent at DeepSeek's busiest hours, and less when it comes soon after another one, because DeepSeek charges less for the long opening instructions it has just read. The site makes at most 300 of these a day; after that only "Where did you read or hear this?" shows. Like the question limits below, that count starts again when the site restarts.

**After switching it on:** write a statement with a piece of evidence and no link, and press **Read my statement**. Check that "Where did you read or hear this?" appears under the evidence. Type an answer, press **Add to my statement**, and check that the line is added at the end of the statement before you post.

### Asking the database

**Ask**, in the menu, opens a page for questions about the whole database. Each issue page also has a box, **Ask about this issue**, under the evidence and above the posts, for questions about that issue and the issues that are part of it. Anyone who can read the database can ask, in plain words.

The answer is two or three sentences that sum up what the database holds, including views that differ and how many people hold each one. A question that asks for more, such as "Tell me more" after an answer, gets up to five short paragraphs. It goes on from the question before it, so it is never kept or listed on its own. Each paragraph ends with numbered sources, the posts it comes from, each with a link to its issue. A paragraph that cannot be tied to a post is never shown.

The three guiding documents can be asked about too. A question that names the Declaration, the Charter, the statement of purpose, an article or a principle, such as "What does the UDHR say about privacy?", is answered with the article or principle quoted word for word, and the source reads "Guiding document: Universal Declaration of Human Rights.", linked to that document on the About page. Asked whether a solution fits an article or a principle, the answer quotes it, says plainly whether it fits (yes, partly or no) judged by the words alone, says where the solution's own words meet it and where they do not, and gives the views people have posted. A quotation that is not word for word in the document is never shown. When the database holds nothing on the question, the answer says "The database does not say anything about this yet." Answers can still be wrong, so the page asks readers to open the posts and check. A person's earlier questions on the page go with the next one, so they can follow up.

**Questions about yourself.** Anyone signed in can ask "Who am I?" and is answered with their name and what the database holds of theirs: how many statements they posted, the issues they raised, the solutions they proposed, approve and oppose, and the articles and principles of the guiding documents that their statements and questions cite. "What have I posted?", "What have I approved?", "What have I opposed?" and "What have I proposed?" list each of those, and "Tell me more" straight after gives a longer list. "What is the status of solutions that I have approved?" gives, for each one, how many people approve and oppose it so far, how much evidence supports and refutes it, and whether others have posted about it since. The database keeps no decisions, so a solution's status is where support stands today, and the answer says so. These answers are shown only to the person who asked: they are never kept, never listed under the box or on Home, and other people never see them. Someone who is not signed in to an account of their own is told the site cannot tell who they are.

**Questions about the counts.** "Which proposed solution has the most approval?", "Which solution is most opposed?" and "Which issue is most discussed?" are answered from the counts themselves, for the whole database, or for one issue when the question is asked on that issue's page or names the issue, as in "Which solution for homelessness has the most approval?". Solutions that share first place are named together. These answers are kept and listed like any other.

The site answers both kinds of question itself, straight from the database, without DeepSeek. So they are quick, cost nothing, do not count toward the daily limits below, and work even when DeepSeek is not set up. Questions that have nothing to do with the database, such as "What time is it?", still get "The database does not say anything about this yet."

On the page, the newest question and answer of a visit are on top, right under the box, with the earlier ones below.

The site can be asked about itself too, for now only by the people Home is on for (the preview). For them, while the About page is on, the language model is given the About page's text above the three documents, so a question such as "Which language model is being used by the prototype?" or "Where does this site run?" is answered from it, and the source reads "About this site.", linked to the About page. Whatever you change in that text changes the answers too: the site's description lives in `app/templates/_about_site.html` in the repository.

**The latest questions are listed for everyone.** Under the box, the Ask page shows the ten questions most recently answered anywhere, and each issue page the five asked about that issue, each a link to the answer it got. A question is listed for everyone only once it got an answer, and never shown with the name of who asked. With Home on (below), the database also notes who asked, so each person's own questions can be listed on their My posts page. A question the database holds nothing on yet is kept too, for the person who asked it alone: it shows only in their own Recent posts and My posts until it is answered. A tap on it in either list puts it back in the box on Home, ready to ask again or change. The same question asked again moves to the top, with its newest answer. A kept answer is shown with the day it was given and an Ask again button, and only while the posts it rests on are unchanged: once one of them is edited or deleted, the page says so and offers Ask again instead, so an answer never keeps words a writer has taken back. Questions asked before 30 October 2026 have no answer kept; a tap puts one in the box. If a question or an answer that should not be listed ever appears, tell whoever helps you with the site; it can be removed from the database. DeepSeek reads each question together with the posts it is answered from; anonymous posts go without a name, and email addresses, countries and postal codes never go.

**Cost:** a question costs at most about half a US cent, and less after the first question of a spell, because DeepSeek charges less for the long opening instructions it has just read. Each person can ask 30 questions a day, and the site answers 300 a day in all, so a full day at the limit costs at most about 1.50 US dollars.

**The daily limits start again when the site restarts.** They are kept in the site's working memory, not in the database. When the site restarts, after a new version or a change in Render, both counts start again from zero. So 300 is a ceiling for each time the site starts, not a firm total for the day. If DeepSeek's usage page ever shows more than you expect, switch asking off and tell whoever helps you with the site.

Without a DeepSeek key, the page says "Asking needs the language model, which is not set up." If an answer says "The question could not be answered just now", wait a minute and ask again. If it keeps saying so, check your DeepSeek balance and the language model line in the back room, as in "When reading stops".

**After switching it on:** open an issue with a few posts and ask one of your own questions, for example which solutions have the most approvals, or why people oppose them. Check that the answer names its sources and that each source links to its issue. Then ask about something the database does not hold, and check that it says "The database does not say anything about this yet." Then ask what the Declaration says about privacy, and check that the answer quotes Article 12. Last, ask "Who am I?" and check that the answer gives your name, and ask "Which proposed solution has the most approval?" and check the numbers against that solution's page.

### After switching anything on

Whoever helps you with the site can run its read only check against the live address. It now also says whether the About page and Ask are switched on or off, so a switch that did not take shows up straight away.

## The Home page

Home puts Write and Ask in one box. It has its own switch in Render, `HOME_ENABLED`, and until it is set the site looks exactly as it does now.

The switch has three settings:

* `preview`: only the accounts whose emails are listed in `HOME_PREVIEW`, separated by commas, see Home. Everyone else sees the site as before. This is how you try it first.
* `on`: every signed-in member sees Home.
* `off`, or no value: nobody does.

To try it:

1. Sign in to Render and open your service.
2. Click **Environment**.
3. Add `HOME_ENABLED` with the value `preview`, and `HOME_PREVIEW` with your account's email. Click **Save**. Render restarts the site. This takes a few minutes.

When you are happy with it, change `HOME_ENABLED` to `on` and save. To go back, set it to `off`. Switching never changes what is already in the database. While Home is on for someone, the database notes which questions they asked, so their own list holds them on every phone and computer. The site never shows that to anyone else, but a copy downloaded from the back room includes it.

With Home on, the menu reads Home, Issues, Enter a person, My posts, My account, About. Home invites people to write what they think, or ask a question. The site tells a statement from a question by itself, without calling the language model: a statement goes to the form as before, and a question gets its answer right under the button. When the site can't tell, it asks the writer: "Is this a statement to post, or a question to ask?" If it guessed wrong, a link under the button sends the same words the other way.

Under the button comes "Recent posts": the statements and questions of everyone, mixed together, newest first. A statement looks as it always has; a question is a link to the answer it got, with the issue it was asked about, and never shows who asked it.

My statements becomes My posts: each person's own statements and questions, mixed the same way, newest first. Questions asked before Home was on for that person are not in it, because the database did not note who asked them then.

The same box sits at the top of the Issues, My posts and About pages, and takes what is written there to Home. On the page of an issue, a solution or a piece of evidence it sits right under the name, where "Write about this" was: what is written there goes to Home about that issue, solution or evidence, so a statement is filled in for it and a question is answered about it.

Home answers questions only when `ASK_ENABLED` is on as well. Without it, Home posts statements, nothing on it mentions asking, and the lists hold statements only.

## Phone app keys

This part is new in version 0.4. It lets an app on a phone, with its own small language model, read the database and post to it for one member. It has its own switch in Render, `DOOR_ENABLED`, and until it is set nothing on the site changes.

To switch it on:

1. Sign in to Render and open your service.
2. Click **Environment**.
3. Add `DOOR_ENABLED` with the value `true`. Click **Save**. Render restarts the site. This takes a few minutes.

To switch it off, delete the value and save. Keys that people made are kept but stop working, and they work again if you switch it back on.

With the switch on, My account has a new last section, "Phone app key":

* **Make a key** shows a long key, once. The person copies it into the app on their phone right away. The site keeps no copy that could be read back, so a lost key cannot be shown again. They make a new one.
* **Make a new key** replaces the key. The old one stops working at once.
* **Withdraw the key** stops it working, with no new one.
* A new key can only read. **Let this key post statements** lets the app post in that person's name, and **Stop this key posting** takes that back.

Any member can make a key. A key belongs to one person. It can do less than that person can do on the website, and it never opens the back room, not even yours.

What an app can do with a key:

* Find the issues, solutions, evidence and statements that match a question, each with a link to its page. For an issue, the first thing found is a short summary that the site counts itself: how many people claim it, which solutions have the most support, and what evidence was given.
* Open one of them and read what the site holds on it.
* Post a statement, when the person has allowed it. The app can send the statement with its form filled in, or just the statement as written. A statement sent as written can have its form completed on the website, through Edit. The site's answer to the app gives the address of that statement's Edit page, so the person can go straight to it. If the app names an issue that is not in the database, and exactly one issue there holds all the words of that name, the statement is filed under that issue and the answer says so. For example, "World government" is filed under "Need for world government".

Nothing an app asks is sent to the site's language model. The site only hands back what it holds, and the phone's own language model writes the answer. A statement posted anonymously stays anonymous.

A statement posted from a phone looks like any other. The person who wrote it can edit or delete it on the website. It does not get a place, a check of its links or follow-up questions. Those belong to the form on the website.

There are daily limits, so a lost key cannot be used to copy everything out: each key can find and open 200 times a day and post 20 times a day, and all keys together can make 2,000 calls a day. If someone loses a phone, they sign in on the website and withdraw the key. If you switch a person's account off in the back room, their key stops working too.

A copy downloaded from the back room does not hold keys. After a copy is put back, everyone who had a key makes a new one.

The description for a developer who wants to connect another app is in `docs/door.md`.

## Looking without an account

This part lets newcomers look around the site before anyone has entered them, so the first step to joining is as small as it can be. It has its own switch in Render, `GUEST_VIEW_ENABLED`, and until it is set nothing on the site changes: every page still asks people to sign in. It works only together with accounts (`ACCOUNTS_ENABLED`).

To switch it on:

1. Sign in to Render and open your service.
2. Click **Environment**.
3. Add `GUEST_VIEW_ENABLED` with the value `true`. Click **Save**. Render restarts the site. This takes a few minutes.

To switch it off, delete the value and save. Nothing in the database changes either way.

What a visitor without an account can open:

* The Issues list, and search on it.
* Each issue's page, with its claims, evidence, proposed solutions and how many approve and oppose each one.
* The page of each solution and each piece of evidence that those pages link to.
* About, when it is switched on.
* The sign-in page, which then also has a link, "Look around without an account".

On every one of these pages a band under the menu says: "You are looking around without an account. To post, approve or ask a question, write to John Kintree at jkintree@gmail.com and ask to be entered." Under it, "Already have an account? Sign in" takes members to the sign-in page and back to the same page afterwards. The menu reads Issues, About and Sign in.

What a visitor without an account never sees:

* Anyone's name. Everyone taking part joined a closed group, so a post reads "A member" in place of its writer's name, and the lists of who claimed an issue, who proposed a solution and who submitted evidence are left out. The counts stay as they are. A post made anonymously still reads "Anonymous", and the place under a post is left out too. Emails, countries and postal codes are never shown to anyone, as before. Words people wrote themselves are shown as written, so a name someone typed into a statement, or into the name of an issue, solution or piece of evidence, can be read.
* Home, Write and Ask, approve and oppose, My posts, My statements, My account, Enter a person, the back room, phone app keys, and the lists of questions people asked. Asking for any of them sends the visitor to the sign-in page, as now. Ask stays closed because every question is a call to the language model, which costs money.

Nothing a visitor without an account does is written to the database.

The site also asks search engines to stay away while this is on. Every page a visitor without an account sees carries a "noindex" note, and the site answers `/robots.txt` with a line that keeps search engines out of the whole site. People can still share a link to an issue, and it opens for whoever follows it.

The address in the band is the one you publish in the project's ROADMAP. To use another, add `GUEST_CONTACT_EMAIL` in Render with the new address. The rest of the band's wording is a draft for you to change.

Whoever helps you with the site can run its read only check after the switch: it says whether the Issues page opens for visitors without an account or sends them to sign in.

## Guests on Home

This part lets a visitor without an account try the site as well as read it: they can open Home, ask a question, and write a statement to see the form the language model fills in from it. It has its own switch in Render, `GUEST_HOME_ENABLED`, and until it is set nothing changes: Home still sends a visitor without an account to sign in. It works only together with "Looking without an account" (`GUEST_VIEW_ENABLED`).

To switch it on:

1. Sign in to Render and open your service.
2. Click **Environment**.
3. Add `GUEST_HOME_ENABLED` with the value `true`. Click **Save**. Render restarts the site. This takes a few minutes.

To switch it off, delete the value and save. Nothing in the database changes either way.

What a visitor without an account can then do:

* Open Home. The menu gains "Home", and the site's name opens it.
* Ask a question in Home's box. It is answered from the whole database, with its sources, as for a member. Every member's name reads "A member", in the answer and in its sources, and the language model itself is given no names. This needs Ask to be switched on (`ASK_ENABLED`); without it Home only reads statements.
* Write a statement and press the button. The language model reads it and the form opens, filled in with the issue, the claim, and any evidence and solution, with the lines under "What this would add". They can change the form to see how it works.

What they still cannot do:

* Post. The form has no Post button for them. In its place a line says: "This is the form the language model fills in from a statement. You are looking around without an account, so nothing here is added to the database. To post, write to John Kintree at jkintree@gmail.com and ask to be entered." The site also has no address that would take a post from them, so nothing they do is written to the database.
* Have a question kept. A question from a visitor without an account is answered and then forgotten. It is in nobody's list.
* Have a link read. The pages behind evidence links are read only for members.
* Approve, oppose, edit, see My posts or My account, or anything else that needed an account before.

The band under the menu then reads: "You are looking around without an account. To post or approve, write to John Kintree at jkintree@gmail.com and ask to be entered."

Every question and every statement a visitor sends is a call to the language model, which costs money, so visitors have limits of their own, apart from the members':

* One visitor: 10 a day, questions and statements together. To change it, add `GUEST_HOME_PERSON_DAILY` in Render with another number.
* All visitors together: 100 a day. To change it, add `GUEST_HOME_SITE_DAILY` with another number. With `0`, no visitor can use the language model at all.
* All visitors together: 5 in any minute.

A visitor who reaches a limit reads a line that says so and asks them to come back tomorrow, or to write to you and ask to be entered. The site tells one visitor from another by the address their request comes from, so several people behind one connection share one count. The counts start again whenever the site restarts. Members' limits are not touched by any of this.

The wording on a visitor's Home is a draft for you to change.

Whoever helps you with the site can run its read only check after the switch: it says whether Home opens for visitors without an account or sends them to sign in.

## Who to ask

For accounts, entering people and the back room, you are in charge. For anything that means changing how the site works, or putting a copy back, ask a developer. The list of things planned for later came with this guide. Hand it to whoever helps you, so nobody starts from scratch.

# The database on your phone

These steps put the Open Collective Intelligence database on an Android phone. A small language model runs on the phone itself, in an app called Hanami. You ask it a question and it answers from the database, with links. You give it a statement and it posts the statement for you, after you have read it and approved it.

You set it up once.

The pictures are from a test phone, so the address in them is a test address. You type the address of the website.

## What you need

* An Android phone. Hanami asks for Android 8 or later and 4 GB of memory. With 6 GB or more it runs better.
* Wi-Fi, for one download of about 1.1 GB.
* Your account on the website.

## 1. Install Hanami

1. On the phone, open Hanami's download page: https://github.com/NotCherry/LFM3Pocket/releases
2. In the newest release, tap the file whose name ends in `arm64-v8a.apk`. It is about 65 MB.
3. Open the file when it has downloaded. Android may ask you to allow your browser to install apps. Allow it, and tap **Install**.

These steps were checked with Hanami 0.36.0 and 0.39.0.

## 2. Download the language model, once, over Wi-Fi

1. On the phone, open Liquid AI's page for it: https://huggingface.co/LiquidAI/LFM3-Omni-2B-GGUF
2. Tap **Files and versions**.
3. Download the file named `LFM3-Omni-2B-Q4_K_M.gguf`. It is about 1.1 GB, so wait for it to finish.

## 3. Open the language model in Hanami

1. Open Hanami. Its first screen says **No model loaded**.
2. Tap **Set up**. This opens Settings.
3. Scroll down to **ADD GGUF FILES** and tap **Open model from storage**.
4. Android shows your downloads. Tap the file you downloaded.

Hanami loads it and says **Text model ready · offline** at the top. Under **SAVED MODELS** the file is marked Loaded and Default, so Hanami opens with it every time.

![Hanami's first screen](phone-setup/first-open.png)

## 4. Make your key on the website

It is easiest to do this in the phone's own browser, so you can copy the key and paste it.

1. Sign in to the website and open **My account**.
2. At the bottom, under **Phone app key**, click **Make a key**.
3. Copy the key now. It is shown once and never again. If you lose it, make a new one.

The key lets the app read the database for you. It cannot post until you let it, in step 7.

## 5. Tell Hanami where to ask

1. Still in Settings, scroll down to **WEB SEARCH**. To come back to Settings later, tap **⋮** at the top right of the chat, then **Settings**.
2. Tap **SearXNG**.
3. In the first box, type the website's address with `/mcp/search` on the end: `https://<the website's address>/mcp/search`
4. In the second box, paste your key.
5. Tick **Use web search for new questions**.
6. Tap **Test search**. Hanami answers **Connected**. If it adds that the search returned 0 results, that is fine: its own test word is simply not in the database.
7. Tap **Save search**. Hanami answers **Web search saved (SearXNG).**

![The web search settings](phone-setup/search.png)

## 6. Tell Hanami where to post

1. Still in Settings, tap **Advanced** at the top.
2. Scroll down to **MCP Servers** and tap **Add MCP server**.
3. For the server name, type `OCIpost`.
4. For the endpoint URL, type the website's address with `/mcp/post` on the end: `https://<the website's address>/mcp/post`
5. For the Bearer token, paste your key again. This box shows the key in plain letters, so do it where nobody is reading over your shoulder.
6. Tap **Save**.
7. Tap **Sync tools**. Hanami answers **Synced 1 tool(s) from OCIpost.**
8. Tap **Save** at the bottom, then **Back to chat**.

![The form for a new server](phone-setup/add-server.png)

![The server, added](phone-setup/servers.png)

## Ask your first question

1. Tap **New chat**.
2. Type a question, for example: What does the database say about world government?
3. Tap **Send**.

Under the title Hanami shows **Web search · local model**. The answer appears with numbered links under it. Each link opens that issue, solution or statement on the website.

![An answer with its links](phone-setup/answer.png)

If the database holds nothing on your question, Hanami says it found nothing, or answers from what its language model knows by itself. An answer from the database always has the numbered links.

## 7. Post your first statement

First let your key post. On the website, open **My account** and click **Let this key post statements**. You do this once.

Then, in Hanami:

1. Tap **New chat**.
2. Type **Post this statement to the database:** and then your statement. For example: Post this statement to the database: Towns should keep their public libraries open on Sundays. Many working people can only visit on that day.
3. Tap **Send**.

Hanami shows a form, **Android action**, with your statement and what the language model took from it: the issue, and any solutions and evidence. Nothing has been posted yet.

![The form, waiting for you](phone-setup/approve.png)

4. Read the form. It should hold only what you said.
5. Tap **Approve** to post it, or **Reject** to post nothing.

After you approve, a tick appears beside **MCP tool**. Your statement is now on the website, in your name, like any other.

![After you approve](phone-setup/posted.png)

The form on the phone cannot be changed, only approved or rejected. If it left something out, approve it and complete the statement on the website through **Edit**. After you approve, the website's answer under **Output** gives the address of that page for your statement. If the issue in the form was close to one already in the database, the answer also says which issue your statement was filed under. Open it in your browser, signed in, and you are in the website's own form. If it holds something you did not say, reject it and send the statement again.

Always begin with the words "Post this statement to the database:". Without them Hanami may take your statement for a question and answer it.

## If something does not work

* **Test search says the search test failed, with HTTP 401.** The key is missing or not quite right. Paste it again in the second box. If you no longer have it, make a new key on the website and paste that one in both places.
* **Test search asks for an HTTPS address.** The first box is empty, or the address does not begin with `https://`.
* **An answer has no numbered links.** Look under the chat's title for **Web search · local model**. If it is not there, go to Settings and tick **Use web search for new questions**, then **Save search**.
* **You approved a statement and it was refused.** Hanami shows the website's reason under **Output**. If it reads "This key can only read. Let it post from My account on the website.", do that, and send the statement again.
* **Hanami answered your statement and showed no form.** Begin with the words "Post this statement to the database:".

## Good to know

* Your questions and the answers stay on the phone. The website only hands back what it holds, and nothing you ask is sent to the website's language model.
* A statement you post anonymously on the website stays anonymous to every app.
* Each key can ask 200 times a day and post 20 times a day.
* If you lose the phone, sign in on the website, open **My account** and click **Withdraw the key**. The key stops working at once.
* To stop the app posting but keep it reading, click **Stop this key posting**.

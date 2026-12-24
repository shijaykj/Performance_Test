# Daily Interview Coach

Three Apple Shortcuts and one Home Screen widget. No app, website or server.

| Shortcut | What it does |
|---|---|
| **Daily Interview Question** | Sends one senior-level question per day as a notification, takes a voice or typed answer, has Claude score it, and saves the result. The same menu can show an ideal answer or move to a new question |
| **Mock Interview** | 10 minutes, one question at a time, by voice or typing. Claude scores every answer at the end and suggests improvements |
| **Learning Progress** | Shows average score, score per topic, weakest topic and what to study next. You can also record a score by hand |

Topics rotate through JMeter, Java, SQL and Performance Engineering. The 60 questions are stored inside the
shortcuts, so picking one needs no network and costs nothing.

## Install on iPhone 15 Plus

You need iOS 18 or later, the Shortcuts app, the Claude app (signed in), and iCloud Drive turned on.

1. Turn on dictation: **Settings > General > Keyboard > Enable Dictation**.
2. Get the three files from the `signed` folder onto the phone (AirDrop, or save them to Files).
3. In **Files**, tap each `.shortcut` file, then **Add Shortcut**.
4. *Daily Interview Question* and *Mock Interview* ask for Claude access. Leave `FREE`, or paste an API key (see below).
5. Keep the names exactly as they are.
6. Run each shortcut once and choose **Allow** or **Always Allow** when iOS asks about files, notifications, dictation and the clipboard.

### Add the widget

1. In Shortcuts, create a folder called **Interview Coach** and move the three shortcuts into it.
2. Hold an empty part of the Home Screen, then tap **Edit > Add Widget > Shortcuts**.
3. Choose the **medium** size and tap **Add Widget**.
4. Hold the widget, tap **Edit Widget**, and choose the **Interview Coach** folder.

### Get the question every morning

1. In Shortcuts, open **Automation**, tap **+**, then **Time of Day**.
2. Pick a time and **Daily**, choose **Run Immediately**, and select **Daily Interview Question**.

Apple does not let a shared shortcut create this for you.

## The Daily Interview Question menu

| Choice | What happens |
|---|---|
| Answer by voice / Type my answer | Claude scores the answer and it is saved to the CSV |
| View ideal interview answer | Claude writes a full model answer. Afterwards you can practice it, go to the next question, or return to the menu |
| Next question | Moves to the next topic and shows a question you have not seen |
| Not now | Closes the shortcut |

- **Next question with an API key:** Claude writes a new question and is told your last 40 questions, so it avoids them.
- **Next question on FREE:** you get an unseen question from the stored 60 at once. When a topic runs out, the shortcut
  asks the Claude app for a new one, with the usual copy and paste.
- Practicing after viewing the ideal answer is saved with the mode `Practice`. Learning Progress counts those scores too.

### Update from an earlier version

1. Delete the old **Daily Interview Question**, then add the new file under the same name. Your results stay in iCloud Drive.
2. Paste your API key again if you use one.
3. Move the shortcut into the **Interview Coach** folder, so the widget shows it.
4. Open your morning automation and select the shortcut again.

## Claude access and cost

| | FREE (default) | Claude API key |
|---|---|---|
| Cost | Nothing extra. Uses your normal Claude app allowance | Pay per use, no subscription. Separate from a Claude Pro or Max plan |
| Steps | The prompt is copied and Claude opens. Paste, send, copy the reply, return to Shortcuts | None. The score appears by itself |
| Set-up | None | Create a key and add credit at platform.claude.com |

Estimated API cost with Claude Opus 5.6 ($4 per million input tokens, $20 per million output tokens):

- Daily question: about 2 to 3 cents
- Mock interview: about 5 to 8 cents
- Ideal answer: about 3 to 5 cents
- New question written by Claude: about 1 cent
- 30 daily questions and 8 mock interviews a month: about $1 to $1.50

These are estimates from typical answer lengths, not measured bills. Set a monthly spend limit in the Console.
To use a cheaper model, edit the Text action that contains `claude-opus-5-6`. Anthropic keeps Opus 5.6 API data for 30 days.

**Keep the key private.** It is stored as plain text in the shortcut. Do not share the shortcut after adding one.

### Optional: free and automatic

The Claude app has its own **Ask Claude** action, which uses your normal allowance. Apple needs its exact internal
ID to include it in a file, and that ID is not published, so you have to add it by hand:

1. Edit the shortcut and find the comment that starts **OPTIONAL UPGRADE**.
2. Delete the alert, URL, Open URLs, Wait to Return,
   the "Did you copy" menu and the If after it.
3. In their place, add **Ask Claude** with the **Prompt** variable, then **Set Variable** named `Reply` with its result.

## Your data

Results are in **Files > iCloud Drive > Shortcuts > `interview_coach_log.csv`**, with the columns
Date, Mode, Topic, Score, Question, Answer and Feedback. Only the question, your answer and, for a new question, your recent questions go to Claude.
Every question shown by Daily Interview Question is also kept in `interview_question_history.txt`, in the same folder. `NA` means no score was found, and those rows are left out of the averages.

## Good to know

- The 10-minute limit is checked before each question, so the last answer can run over.
- Double quotes in answers become single quotes, and line breaks become spaces, to keep the CSV valid.
- To change questions, edit the List action in both shortcuts. Keep `Topic :: Question` and keep 60 lines.

## Rebuild and validate

```bash
git clone https://github.com/viticci/shortcuts-playground-plugin
pip install regex
interview-coach/src/validate.sh "$PWD/shortcuts-playground-plugin/claude"
```

This rebuilds the files in `unsigned`, runs the Shortcuts Playground validator, then simulates the logic. On a Mac, sign with
`shortcuts-playground-plugin/claude/bin/sign-shortcut "interview-coach/unsigned/<name>.xml" --output-dir interview-coach/signed`.

The files in `signed` were signed through RoutineHub's HubSign service, because Apple's signing tool only runs on a Mac.
Their contents were unpacked afterwards and match `unsigned`.

# How this profile page works

My GitHub profile page is built from one settings file. A script draws the page and checks it, and GitHub keeps it fresh.

```
profile.toml   →   build.py   →   README.md + assets/pixel   →   what visitors see
 what it says      checks and                ↑
 and its look      draws              refresh.py, every morning on GitHub:
                                      new photo, newest commits, new forecast, demos that stopped
```

## What happens by itself

GitHub runs `.github/workflows/profile.yml` every morning and after every push. It builds the page and saves it.

| News | What happens |
|---|---|
| I change my GitHub photo | the photo on the About card follows |
| I commit to my public repositories | the big screen in the room shows my newest commit messages once a week: a few of every project, features and fixes first, long ones shortened |
| my dengue API has a new forecast | the map and its date follow |
| a demo does not answer two days in a row | its card and its links leave the page, I get an email, and it comes back when the demo answers again. A free server that sleeps gets ten minutes to wake up |
| I change `profile.toml` anywhere, even on my phone | GitHub builds the page and saves it |
| `README.md` was changed by hand | the next build puts the page back |
| a link breaks | I get an email on Monday |

These saves are made by `github-actions[bot]`, so they are not my commits and do not count as contributions of mine.
Each kind of news can be switched off under `[auto]` in `profile.toml`. `refresh.py` keeps what it found in `auto.json`.

A second workflow, `tests.yml`, runs all test cases for every proposed change and whenever the code changes. New words in `profile.toml` do not need it, so they are online faster.

## Update it

**On a computer**

1. Get the newest version first, because GitHub may have saved something: `git pull --ff-only`
2. Change the words in `profile.toml`.
3. Build and look at the page. The preview shows computer and phone, dark and light:

   ```bash
   python3 profile-studio/build.py --preview
   ```

   - **All checks passed:** the files in this repository are new. The page number at the end is the same on every computer that builds the same page.
   - **Please fix this:** nothing was written. The message says what to change.
4. Commit the settings and the page together:

   ```bash
   git add README.md assets/pixel profile-studio
   git commit -m "docs: add <what changed>"
   git push
   ```

**When Git reports a conflict:** the robot saved its news while I was working, so the built files clash. The settings do not, so build again:

   ```bash
   git fetch origin
   git merge origin/main
   python3 profile-studio/build.py
   git add README.md assets/pixel profile-studio
   git commit --no-edit
   ```

**On a phone:** open `profile-studio/profile.toml` on github.com, tap the pencil, change the words and commit. GitHub builds the page in a few minutes. If something is wrong, the page stays as it was and GitHub sends an email. The curly quotes that phones like to type (“ ”) work too.

## Change the look

See every choice as pictures first (this changes nothing):

```bash
python3 profile-studio/build.py --choices
```

Then change one word under `[style]`:

| Setting | Choices |
|---|---|
| `colours` | `lagoon` (teal and amber), `midnight` (blue), `forest` (green and gold), `violet` (violet and pink), `graphite` (grey and mint), `sunset` (wine red and coral) |
| `look` | `pixel` (stepped corners, pixel titles), `soft` (round corners, pixel titles), `clean` (round corners, normal titles), `code` (square corners, titles like code) |
| `font` | `friendly`, `modern`, `technical`, `engineer`, `round`, `book` |
| `window` | what the window of the room shows: `colombo`, `hills` (with a moving train), `sigiriya`, `beach` |
| `order` | the parts of the page from top to bottom; `demos`, `tools`, `results` and `featured` may be left out |

Every combination works in dark and light mode and on phones. The text in the projects table always has GitHub's own font.

The cards under "Live demos" have the colour of their project, in every theme. A new colour for them is a line in `studio/posters.py`.

A new colour theme is a block in `studio/themes.py`. A new project icon is a drawing made of text in `studio/sprites.py` and one line in `studio/icons.py`.

## What to change

| When this happens | Change this in `profile.toml` |
|---|---|
| a new project | copy a `[[projects]]` block to its place in the order; `icon` is a name from the list, or `"auto"` |
| a project goes live | add `demo = "https://…"` (and `docs` for API docs) |
| a live project gets its card under "Live demos" | `big` (one huge number or word), `big_words` (what it means), `short` (one line under the name), `screen`, `screen_phone` and `screen_words`; `colour` if I want a certain one. `prepare_picture.py demo` and `phone` cut out the part of the app that says the most |
| new results | the row of the project, its demo card (`big`, `big_words`, `short`) and, if it is on the big card, `[featured]` |
| another project deserves the big card | `[featured]`: the chart and the steps are optional, and the picture can be a real screenshot |
| I start something new | the `bolt` line under `facts` |
| I found an internship | `status` (or leave it out), and a fact with `icon = "work"` |
| I pass an exam | copy a `[[certificates]]` block with the official badge; a medal appears in the room (the wall has room for six) |
| I finish a course | copy a `[[more_certificates]]` block to its place in the order |
| an award | a line in `awards`, and a `cup` fact if it is a big one |
| anything else: open source, talks, a timeline, a recommendation, a screenshot | a `[[sections]]` block; there is an example of all five kinds |
| a portfolio site or CV online | a `[[me.links]]` block adds a button and a line at the end |
| a new tool | `[[tools]]`; its logo appears by itself. A project must use it, or `[proof]` must say where it is proven |
| a new badge or screenshot | `python3 profile-studio/prepare_picture.py` makes it the right size and removes private data from it |
| the next project gets a place in the room | `frame = "robot"` in `[room]` hangs its icon on the wall |
| visitors should read what every object in the room stands for | `explain = true` in `[room]` shows a folded list near the end of the page |

GitHub itself shows my round photo, name, bio, pins and the green contribution graph. I change those on github.com.

## Rules the build enforces

- A percentage on the results strip must also be in the projects table, and every number on a demo card in the text or the tag of its project, so numbers never disagree.
- The title of the map contains a date like "week of 17 Aug 2026" as long as the robot refreshes the map, because it writes the new date there.
- A team project must say what I did myself, and link to the copy in my account. Its demo card says that a team built it.
- Every tool needs proof.
- A demo card needs a running demo, one huge number or word with its meaning, a line under the name, and a description of its picture. Every project has its own colour.
- A quote needs a link to the place where it can be read.
- Certificates show only the month they were issued.
- Rows stay short: at most 200 letters.
- There is always one line about what I am working on now.
- The page never loses its about card, contact buttons, projects table or certificates.
- No text may leave its card or cover other text, and every colour is easy to read.
- Every line has its right kind: words, a number, a full https:// address, a picture in `pictures/` (small and capital letters count). An empty or misspelled line is never published; the message names it, and guesses what was meant.

A new rule goes into `rules()` in `check.py`, a new kind of line into `FORM` in `form.py`, and both get a test case in `cases/`. The test cases use a small example page (`cases/example`), so new words on my page never disturb them.

## Checks

| Command | What it does |
|---|---|
| `python3 profile-studio/build.py --check` | changes nothing; says whether the page matches `profile.toml` |
| `python3 profile-studio/tests.py` | runs all test cases in one or two minutes: future updates, every style, typical mistakes, the robot's morning, the workflows and the tools |
| `python3 profile-studio/tests.py --list` | says in words what is tested; `tests.py robot` runs only one group |
| `python3 profile-studio/check.py --links` | opens every link and demo |
| `python3 profile-studio/look.py --all` | photographs the page and opens it in 114 combinations of window size and theme; only needed when the drawings or the HTML change |

## The parts

| File | Job |
|---|---|
| `build.py` | reads `profile.toml`, asks for every picture, writes the files |
| `form.py` | what every line of `profile.toml` looks like |
| `check.py` | explains every problem in plain words |
| `tests.py`, `cases` | runs the test cases, one file for each group |
| `refresh.py`, `auto.json` | the morning tour and what it found |
| `studio/palette.py`, `studio/themes.py`, `studio/colour.py` | the colours and the looks |
| `studio/raster.py` | a picture of small pixels with real light: lamps, screens and the moon shine on flat colours |
| `studio/room.py`, `studio/things.py`, `studio/window.py` | the room, the things in it, and its window |
| `studio/canvas.py` | a grid of pixels for everything that moves; joins neighbours of one colour into rectangles, so files stay small |
| `studio/art.py`, `studio/cards.py` | one finished picture, and the cards under the room |
| `studio/posters.py` | the cards under "Live demos": one huge number, what it means, and the real app in its window |
| `studio/sprites.py`, `studio/icons.py`, `studio/logos.py` | my drawings written as text, the small icons, and the logos of tools |
| `studio/letters.py`, `studio/fonts` | the shapes of the letters, so text looks the same on every device |
| `studio/readme.py` | the projects table and the HTML that GitHub allows in a README |
| `studio/preview.py`, `studio/choices.py` | show the page the way GitHub does, and every choice of style |
| `look.py` | looks at the page in Chrome like a visitor |

It needs Python 3.11 or newer and nothing else. If `python3` is older on a computer, `python3.12` works too. Only two helpers need a package: `prepare_picture.py` needs Pillow and `look.py` needs Playwright. Their test cases are skipped on a computer without them; GitHub runs them too.

## Why it keeps working

- Every picture is a file in this repository. No outside service can go down or change the page.
- The projects table is real text: visitors can search it, copy it and open every link.
- Photos, screenshots and badges are stored inside the pictures, so they cannot go missing.
- Movement stops for visitors who switched animations off on their device.
- Every picture has a description for screen readers and search engines.

## Thanks

The letters come from Jersey 15, Rubik, Inter, Space Grotesk, IBM Plex Sans, Nunito, Source Serif and JetBrains Mono (SIL Open Font License).
The small icons come from Pixelarticons (MIT), the logos of tools from Simple Icons (CC0) and Devicon (MIT). The licences are in `licences/`; logos belong to their owners.
The Oracle badges are the official ones of my certifications; I only removed the box around them.

# Perfect Cousin

**A copy of your computer that does everything you promised yourself. Copy his homework.**

**[Try it](https://perfect-home-bgrt2.sprites.app)** (no sign-in) · **[Visit his own home](https://perfect-cousin-bgrt2.sprites.app)** · **[Watch the video](https://perfect-home-bgrt2.sprites.app/video)** (106 seconds)

![Two homes side by side. Yours is grey and has a missed call. His is bright and has framed homework on the wall.](docs/two-homes.jpg)

Where I come from, every family has a perfect cousin. You said you would cancel the gym. He cancelled his in June.

So I made one. You promise yourself something. Your computer is copied, and the copy does it: he looks through your papers, finds the rule that helps you, writes the letter, and then calls you to brag. You copy his homework, check it, and send it yourself.

Built for [Fly.io Hack-mas 2026](https://fly.io/hackmas).

## Try it in one minute

1. Press **Hear him brag** next to "I will cancel the gym."
2. Press **Copy his homework**. Every fact shows the line of the contract it came from.
3. Make your own promise, typed or spoken. He works on it live, then your phone rings. Type it in Urdu or Hindi and he answers in the same language.
4. Press **Give him an excuse**. Then give him the same excuse again in other words.
5. Open **his own home**. It is a second computer, and it has lived its own life since 26 December.

## Why this needs Sprites

| In the story | On Fly.io | Why it matters |
|---|---|---|
| He was you, until you made the promises | A checkpoint and a fork, made in 4.6 seconds | He has the same memories, papers and promises because it is the same disk. Nothing was exported or set up twice |
| Two lives side by side | Two Sprites that both keep their disk | They have drifted apart every day since. You can open both |
| He lives next door | A service grant, `family-homework` | Your home can ask for his homework at a private address. Nobody else can |
| He calls every evening at eight | A schedule that wakes his Sprite | He works for about half a minute, leaves a voicemail and goes back to sleep |
| He never gets your passwords | Connectors | There is no key on either Sprite |

## What each connector does

| Connector | Its job |
|---|---|
| **Anthropic** | Claude Opus 5.6 is his brain. It picks the next tool: search, read, count days, write, call |
| **Box** | The family's paper drawer. Contracts and receipts come from there, and his finished homework goes back in |
| **Pinecone** | Finds the right clause in a contract, and remembers your excuses by what they mean. "Too cold" and "it was raining" are the same excuse |
| **Deepgram** | His voice on the phone, in English, Urdu or Hindi, and your promise when you say it out loud |

## No brag without homework

An AI that brags must not lie. So code stands between him and the paper.

- **Every quote is looked up word for word.** If it is not in the paper, the homework is not saved and he has to fix it.
- **Every date and amount must come from a paper or from code.** He never does sums himself. This is a real line from his work log: *"Checked my numbers. 1 January came from nowhere, so I am fixing that."*
- **Code counts the excuses.** He decides which ones mean the same. He cannot invent the number.
- **He never sends anything.** You read the letter and send it yourself.
- **He knows when to stop joking.** "My mother is sick" gets kindness and a calmer voice.

<img src="docs/phone.jpg" width="300" alt="The phone: Bilal, your perfect cousin, is waiting for you to say something"> <img src="docs/homework.jpg" width="520" alt="The cancellation email on lined paper">

## A week in his life

Nobody writes these. Every evening his Sprite wakes up, he reads the papers again, works out what waiting costs that day, and leaves a voicemail. Then he writes one line in his diary.

| Evening | From his diary |
|---|---|
| 27 December | The gym will take its January fee even if he writes tonight, so I let that one go and spent my call on the woman who counted 41 mangoes and is still waiting for someone to ask. |
| 28 December | I was a little too pleased to find that, but I would be happier to see the box gone from beside his door. |
| 29 December | I chose the phone bill tonight because it is the one promise he never gave me an excuse for. |
| 31 December | I can finish a letter perfectly and still not be the one she is waiting to hear from. |

(Three of the four are shortened. The full ones are on [his page](https://perfect-cousin-bgrt2.sprites.app).)

## How it works

```mermaid
flowchart LR
  you([You]) -->|promise or excuse| home
  subgraph fly [Fly.io]
    home["perfect-home<br>your side"]
    cousin["perfect-cousin<br>his side"]
    home -. "copied once, 26 December" .-> cousin
    home <-->|"homework, over a service grant"| cousin
    clock["every evening, 8 pm"] --> cousin
  end
  cousin -->|connectors, no keys| c[Claude] & b[Box] & p[Pinecone] & d[Deepgram]
```

Both Sprites run the same code. Each one knows its role from the Sprite's own name, never from a file, because a copy has the same files.

| File | What is in it |
|---|---|
| [`brain.py`](cousin/brain.py) | Who he is, his tools, and the checks he cannot skip |
| [`excuses.py`](cousin/excuses.py) | How he remembers and counts excuses |
| [`evening.py`](cousin/evening.py) | The voicemail and the diary |
| [`papers.py`](cousin/papers.py), [`sums.py`](cousin/sums.py) | Word for word quotes, dates and money |
| [`web.py`](cousin/web.py) | Both homes, and what visitors may do |
| [`make_cousin.sh`](scripts/make_cousin.sh) | The moment one computer becomes two |

## Real numbers

- Copying the Sprite: 4.6 seconds.
- The five promises on the page: 21 to 52 seconds each.
- A visitor's promise: 20 to 45 seconds. An excuse: 7 to 15 seconds. Both from a handful of tries.
- Both Sprites together, 26 to 31 December: about $0.13, from Fly.io's usage API at list price.
- 40 tests. They need no internet and no AI.

## Known limits

- The family and the papers are made up. The homework, the voicemails and the diary are what he really wrote.
- He does what a computer can do: letters, messages, plans and checklists. He will not go running for you.
- A letter keeps the day he wrote it. The page tells you how late you are, and you have to check the dates.
- Papers must be plain text, in English, with dollars. The page and the microphone are in English too.
- A visitor can make 4 promises a day, and everyone together 50. After that you see the saved ones.
- What visitors type is deleted after a day.

## Run your own family

You need [flyctl](https://fly.io/docs/flyctl/install/), and four connectors in your Fly.io organization: Anthropic, Box, Pinecone and Deepgram. Let them be used by Sprites whose name starts with `perfect-`.

```bash
fly sprites create perfect-home --label family --skip-console
fly sprites spend-limit set perfect-home 2.50
fly sprites grants create family-homework --service homework --source-label family --target-label family
bash scripts/deploy.sh perfect-home
fly sprites exec -s perfect-home -- bash -c 'cd ~/app && .venv/bin/python -m cousin.setup home'
fly sprites config update perfect-home --url-auth public

bash scripts/make_cousin.sh     # one computer becomes two
fly sprites exec -s perfect-cousin -- bash -c 'cd ~/app && .venv/bin/python -m cousin.setup homework'
bash scripts/evenings.sh        # he starts calling at eight
```

The scripts use your personal organization. Set `FLY_ORG` for another one. To run the tests: `uv run pytest`.

## Thanks

The fonts are Rakkas, Baloo 2 and Kalam, under the SIL Open Font License. The flowers, peacocks and borders were drawn for this project, after the painted trucks of Pakistan. The code is under the [MIT license](LICENSE).

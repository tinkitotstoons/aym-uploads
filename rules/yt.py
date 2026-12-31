#!/usr/bin/env python3
"""All rules of the 3 channels in one code (owner, 26 Dec 2026). A run reads only its own card.
 yt.py <aym|tt|adi> <short-make|long-make|short-upload|long-upload|weekly> [YYYY-MM-DD]   card + slots of that day
 yt.py check <aym|tt|adi> <short|long> <plan.json> [video.mp4] [compilation|alphabet]     PASS / FAIL list
To change a rule: replace the old line here, raise VERSION, save claude/rules/yt.py. Never add history."""
import sys, re, json, subprocess, datetime as dt
VERSION = "2026-12-31e"
D = "Mon Tue Wed Thu Fri Sat Sun".split()

# ---------- numbers ----------
# Owner, 27 Dec 2026: the weaker format is cut (Studio data to 23 Dec): tt Shorts 1 a week (Fri). Owner, 30 Dec 2026: aym longs are PAUSED, none is made (runs long={}; before: {"Mon":[2],"Thu":[3]} = Wed, Sun). Changed again only when he says.
N = {
 "aym": dict(name="ASK YOUR MIND", short=(50, 60), long=(180, 240), slack=15, fps=0,
  time=dict(short="7:00 PM", long="7:00 PM"),
  runs=dict(short={"Mon":[1],"Tue":[1],"Wed":[1],"Thu":[1,2],"Fri":[2,3]}, long={}),
  kind=dict(short=dict(zip(D, "Human Behaviour,Life Lessons,Psychology,Motivational,Moral Story,Psychology,Motivational".split(","))),
            long=dict(Wed="Moral Story / Psychology in turn", Sun="Motivational / Human Behaviour / Life Lessons in turn"))),
 "tt": dict(name="Tinkitots", short=(20, 35), long=(210, 270), slack=15, fps=60,
  time=dict(short="10:00", long="10:00"),
  runs=dict(short={"Thu":[1]}, long={"Mon":[1],"Tue":[1],"Wed":[1],"Thu":[1,2],"Fri":[2,3]}),
  kind=dict(short=dict(Fri="Gaana / Achhi Aadat / Hamare Madadgaar in turn"),
            long=dict(Mon="Seekho: GINTI", Tue="Gaana", Wed="Seekho: ALPHABET", Thu="Moti ke Sawal", Fri="Achhi Aadatein", Sat="Gaano ka Guldasta", Sun="Gaana"))),
 "adi": dict(name="Amulya Dhan Invest", short=(30, 45), long=(300, 420), slack=0, fps=0,
  time=dict(short="6:00 PM", long="7:00 PM"),
  runs=dict(short={"Mon":[0],"Tue":[0],"Wed":[0],"Thu":[0],"Fri":[0,1,2]}, long={"Tue":[0],"Thu":[0],"Fri":[1]}),
  kind=dict(short={}, long={})),
}
COMPILATION = ["2027-01-03", "2027-01-10", "2027-01-17", "2027-01-24"]
BANNED = "#viral #viralvideo #trending #facts #hindi #humor #reels #shortvideo #youtubeshorts #ytshorts #shortsfeed #explore #chill".split()
# Owner, 28 Dec 2026: these 4 stand at the end of EVERY title, long and Short; 46 more in the description = 50. Lists: category-tags.json.
TITLE_TAGS = {"aym": "#psychology #motivation #lifelessons #mindset", "tt": "#kids #nurseryrhymes #kidssongs #cartoon", "adi": "#stockmarket #sharemarket #trading #nifty"}
SEBI = r"guarantee|jackpot|multibagger|sure ?shot|double (your|paisa)|paisa double|target price|buy now|khareed lo|kharid lo|pakka munafa"

# ---------- one-time notes: (from, to, channel, job, text); they stop showing by themselves ----------
NOTES = [
 ("2026-12-27","2027-01-01","tt","long-make","The longs of Thu 31 Dec and Fri 1 Jan are the owner's own New Year story: project doc claude/tinkitots/new-year-2027.md (set: claude/tinkitots/kit/pahadi.js). Never make any other video for these two dates. Its Status line says whether he has approved the pictures: not approved → no full render, report that his yes is missing; approved → make them exactly as written there. Their songs come from the owner (RaoMusic): plan key song = \"owner-song\"; no file from him → no render, report."),
 ("2026-12-27","2027-01-02","tt","long-make","Owner 27 Dec: the longs of 28, 29 and 30 Dec were made under the old rules and are poor. REMAKE them under this card with a NEW story each (not the old script), one per run. Owner 28 Dec: never two longs on one day, so a remake does NOT go on its old date: its branch is the next empty long slot after Mon 4 Jan (outbox/tt-<that date>-long). 29 Dec's remake is done (Auto Ko Aayi Hichki, Tue 5 Jan). Open normal slots come first. The Sun 3 Jan compilation only after that."),
 ("2026-12-28","2027-01-09","tt","make","Songs now come from the owner (card, SONG). Tue 29 Dec's long-make run has no slot of its own: it writes and sends him the lyrics for Sat 2 Jan (and Fri 1 Jan's Short if that slot is open) first, then does its other work. The model of a lyrics doc, and of how a finished song is fitted to the picture, is claude/tinkitots/songs/auto-hichki.md + kit episodes/2026-12-29-auto-hichki-long/README.md."),
 ("2026-12-27","2027-01-02","tt","short-make","Owner 27 Dec: ignore the 'already scheduled' note for Tinkitots. REMAKE the Shorts of 28 and 30 Dec under this card with a new story, branch outbox/tt-<date>-short-v2, then the normal slots."),
 ("2026-12-27","2027-01-02","tt","upload","Owner 28 Dec: never two longs, and never two Shorts, on one day. A branch outbox/tt-<date>-<short|long>-v2 is a remake of a date that already has its video: schedule it at 10:00 on the next empty slot of its kind (long: after Mon 4 Jan; Short: next free Friday), write that date in the log, never on its own date. outbox/tt-2027-01-05-long (Auto Ko Aayi Hichki) has the owner's own song: plan key song = owner-song is right. Do NOT touch the old video of that date unless the upload log has the line 'owner: replace old <date>'; with that line set the old one to Private (never delete) and log it."),
 ("2026-12-28","2027-01-02","tt","upload","The longs of Thu 31 Dec and Fri 1 Jan (branches outbox/tt-2026-12-31-long, outbox/tt-2027-01-01-long) follow the owner's songs (2:49 and 2:46): the length line of `yt.py check` is the only FAIL that is accepted for them. Upload and schedule them on their dates."),
 ("2026-12-28","2027-01-02","tt","upload","The Shorts outbox/tt-2026-12-28-short-v2 and outbox/tt-2026-12-30-short-v2 carry the owner's own RaoMusic songs and he chose about 45 s: the length line of `yt.py check` is the only FAIL that is accepted for them. A branch with DO_NOT_UPLOAD.txt is on hold: leave it."),
 ("2026-12-28","2027-01-04","*","upload","A branch handed off before 28 Dec 3 PM, and the two New Year longs, have no plan key `skills`: that FAIL line alone is accepted for them. Every later aym/tt branch needs it."),
 ("2026-12-28","2026-12-30","*","short-make","Shorts up to Wed 30 Dec are already scheduled: make only what the slot list shows as missing."),
 ("2026-12-28","2027-01-02","*","upload","Schedule every outbox branch dated today or later that is not in the upload log, long or Short, on its own date."),
 ("2026-12-28","2027-01-09","tt","make","Title test T-2: follow the A or B format written in next-week-plan.md. Final reading Sat 9 Jan."),
 ("2026-12-27","2027-01-31","*","make","First run with push rights: copy claude/rules/yt.py, fill_tags.py, category-tags.json to rules/ on aym-uploads main if missing or older."),
]

# ---------- cards ----------
MAKE = """MAKE (cloud, night; never open Studio, a browser or the PC; done by 11:00 AM)
1. Slot free? Not in the upload log, no outbox branch. A slot with a passed video is never made again; missing files do not block a slot.
2. Read next-week-plan.md (your slot), script-template.md, and in hook-formulas.md / thumbnail-framework.md only the entry the plan names. Reserve the topic in the log.
3. Script by a separate agent, by project doc claude/rules/script-master.md (owner, 27 Dec 2026): viewer → 5 problems marked → ONE problem → one-sentence promise → 10 spoken + 10 on-screen hooks, best pair → HOOK, VALUE, SOLUTION, CTA on script-template.md → retention cut → ONE CTA with a reason → 10 marks, any under 8 = rewrite that part before the voice starts. It first reads the last 3 scripts and the log, and writes a NEW story for this viewer: no reused story shape, place, hero object, opening or lines. Then brief.md: the ONE feeling + shot list with seconds (what moves, camera, light, sound). Build to it.
4. VOICE (all channels): the free cloned voices, project docs claude/voice-clone/clone_voice.py + refs.py (read the header of clone_voice.py). who: n = narrator and every male line, girl = every female line; tt: kid_boy = Tinku, kid_girl = Chinki, girl = Dadi; adi: S = girl, J = n. Start it right after the script, in the background, in pieces under 9 min; it is slow (Short 15-20 min, 4 min long about 1 h, 6 min long about 1.5 h). No sentence under 5 words on its own line. A BAD line → reword it. Still BAD, or the voice not ready 3 h before 11:00 AM → the whole video in Kokoro, and say so in the report. No ElevenLabs voice in videos (Kanha and the adi voices are retired); never clone anyone else's voice.
4b. Pictures, animation and thumbnails: only by code (Claude + plugins, three.js, Node.js, FFmpeg). ElevenLabs only for music and the live-loop voice. Motion: eased, small pull-back before big moves, nothing frozen, camera never locked > 2 s, new angle per beat. One key light on the subject. Whoosh on fast moves, soft hit on landings, music under the voice.
4b2. MUST, EVERY aym AND tt VIDEO, LONG AND SHORT (owner, 28 Dec 2026: "ab se sabhi video tinkitots and AYM ke yhi skills follow krenge, must he"): load and follow these FOUR skills, none skipped, whatever the time left: animation-director (direction sheet: feeling, movement, light, camera, sound), 3d-scene-keywords (all 8, shot by shot), realistic-3d-scene (displacement, own textures, cut-out plants, instancing, soft shadows, mist, glow; indoors the steps that fit), make-3d-look-real-v2 (real CC0 scans on walls, floor, wood, sky light, contact shadows, film grade). THE BAR is the two New Year longs of tt: final kit in repo tinkitots-kit-: tinkitots-shorts-kit/studio/ny/ (README there; older copy: claude/tinkitots/kit/ny/), how it was built and its cost: claude/tinkitots/new-year-2027.md. Realism is for the set; cast designs never change; tt stays bright and friendly. Put stills next to a New Year still before the full render: plainer than that = not ready. Hands really touch what they hold, ring or fold; closed eyes are a lash line, not white slits (full frames of every such moment are looked at). No time → fewer or shorter shots or start earlier, never a plainer look. Plan key `skills`: {"<skill>": "<what it changed in THIS video>"} for all four; yt.py check reads it.
4c. SKILLS (owner, 26-27 Dec: "sabhi ka use kriye"): load and use every installed skill that fits a step, without asking: animation-director FIRST in every video (its direction sheet goes into brief.md before any code; its checklist on the stills and on a run of frames; its dark-background advice does not apply to tt and bright sets), 3d-scene-keywords, realistic-3d-scene and make-3d-look-real-v2 (sets; outside vehicle scenes use its references/ten-words.md by hand, scans through ph_prep.py), pixelfx-video (effects), video-sound-kit (real SFX), motion-design and animation-styles (motion, graphics), title-sequence-3d, humanizer (script wording), youtube-thumbnail, video-check (before hand-off). Owner, 31 Dec 2026, every aym video: also director (movement, light, camera and sound planned before any frame, beside animation-director) and ad-creative (several hook, title and thumbnail-line options, the best one kept). Name the ones used in the report.
5. Look at stills before the full render. Start the render early, in the background, then wait with sleep.
6. Topic fully finished with its lesson, then (0.4 s later) the red SUBSCRIBE button with tap + bell. Never a cliff-hanger.
7. HASHTAGS (owner, 28 Dec 2026, all channels): 4 fixed ones in every title, 50 in all, the most used of the niche. Write only the title's words; fill_tags.py (project docs claude/rules/fill_tags.py + category-tags.json, never the kit's hashtags.py) adds the 4, the tags and the hashtag line. Then `yt.py check`. FAIL = fix. (yt.py wins over the kit's check.py and rules.json.)
8. ONE separate checker agent after EVERY video: contact sheet + one 3-second strip at 4 frames a second for every 15 s of video (at least three) + script + plan + check output + the contact sheets of the last 3 videos (kit repo sheets/). It judges, one line each: clearly different from the last 3 (place, colours, story, opening)? bodies really move? camera angles good, movement smooth and quick? interesting for this viewer all the way? story new, nothing repeated? clean, correct, honest? plus the card's CHECKER list. Then marks out of 10 for script, picture, camera, body movement and sound. It is told the owner's standard (27 Dec 2026: no "timepass" video, everything at the best level, no shortcoming accepted) and judges as a stranger who owes us nothing. For aym and tt it also compares the sheet with the New Year longs (aym-uploads main: rules/ny-2027-01-01.jpg): clearly plainer picture = FAIL. Any no, or any mark under 8 = FAIL → fix, max 2 rounds; still FAIL → no hand-off, report what is weak with the contact sheet (SendUserFile). PASS → save this video's contact sheet to sheets/<date>-<short|long>.jpg (keep the last 8).
9. Hand-off: aym-uploads branch outbox/<aym|tt|adi>-<post date>-<short|long> with only <base>.mp4.partNN (split -b 45m -d), thumbnail, <base>.sha256, <base>.plan.json. Never an MP4 on main. Finished branches (upload logged) go into cleanup.txt.
Plan keys: viewer, problem, promise, hook_spoken, hook_text, cta_goal, script_scores, shots (aym), skills (aym, tt), title, description, tags, topic_tags, topic_hashtags, category_id, playlists, pinned_comment (not tt), hook_formula, thumb_template, related_long (aym/adi Shorts)."""
UPLOAD = """UPLOAD (PC, built-in browser; Chrome only if the pane cannot do it)
0. NO FIXED PC HOURS (owner, 28 Dec 2026): upload and schedule at any hour, any day, whenever the PC is reachable. The 4:30 PM and 5:20 PM limits and the "re-check every 10 min" / "retry every 5 min" waits in task prompts no longer hold: runs come three times a day (about 11:30 AM, 4:30 PM, 9:30 PM), so nothing waits. Nothing to upload and no follow-up due → end at once, without opening a browser and without a notification. PC not reachable → try 3 times over 10 min, then leave it to the next run; only if the slot's public time comes before the next run, use the fallback (MASTER) and report. The PUBLIC times do not change: always the slot time of the card, never the time of the run.
1. List outbox branches; take those not in claude/uploads/<aym|tt|adi>-upload-log.md. No branch → next run looks again; report a slot as empty only when its public time comes before the next run.
2. Join parts, check SHA-256, `yt.py check`. A plan without the 4 fixed title hashtags or with a number other than 50 hashtags (made before 28 Dec 11 PM) → run fill_tags.py on it first and upload with its result; title too long → cut its words, keep the meaning.
3. Confirm the channel name in Studio (accounts: MASTER). Wrong account → upload nothing. Never press "Create channel". Same title already there → never upload again.
4. File: fetch inside the Studio page from raw.githubusercontent.com/tinkitotstoons/aym-uploads/<commit>/outbox/<file>, check SHA-256, set it on the "Filedata" input by DataTransfer; thumbnail the same way on #file-loader.
5. Clear title, description and tags ("Delete all") before typing the plan's text. Playlists, language Hindi, category, thumbnail, kids setting. Altered content ("AI use"): aym and adi always No (owner's decision, 31 Dec 2026: "AYM and ADI dono ke sabhi video me no krdo"; the man's voice is his own, the woman's is his friend's: "Ldki ki voice bhi mere hi frnd ki he or ldke ki meri"). He was told that YouTube's written exemption names only one's own cloned voice. Write the answer chosen in the log line. A plain API read never shows this field: check it in Studio, or read the reply of the videos.update call that set it. Never press Escape.
6. Schedule (never Publish) at the slot time; past time → publish. After Save wait 8 s, reload, read back title, thumbnail, playlists, date.
7. One line in the upload log. Copy MP4 + thumbnail to the PC folder. Short upload runs also: missing pinned comment and Related video of public videos; Monday = weekly/todo.md; Friday = weekly/<date>-data.md (these follow-ups once a day: skip what the log or file shows as done; missed on its day → the next run does it) (7 + 28 days; per video views, impressions, CTR, AVD, % viewed; % still watching at 0:15 and 0:30; live streams apart).
Titles changed later by hand are the owner's: report, do not change back."""
WEEKLY = """WEEKLY (Saturday, cloud, one agent per channel, Studio closed)
1. Read the newest data file, last weekly file, upload log. Missing data → say so, never invent.
2. One research pass (about 25 web calls): what grew in this niche this month; watch pages in the cloud browser give titles, views, thumbnails, "Show transcript". Save research/<date>-pool.md.
3. LOOK at 2 of our own videos (contact sheet from outbox branches): would a stranger keep watching? Say honestly what is weak.
4. Update only what changed: hook-formulas (max 8), script-template (4th Saturday), competitors + titles + thumbnails (3rd Saturday), full audit (1st Saturday), roadmap check, ab-tests, todo.md (max 5 videos, none edited in the last 14 days).
5. Write next-week-plan.md for the open slots and weekly/<date>.md (1 page).
6. Rules: change a line in yt.py only if data backs it; for each new rule remove or merge one. Structure from others only, never their words, tunes, characters or pictures.
Never: name, handle, logo, banner, cast, monetisation, the number of videos a week (suggest only), buying engagement, deleting videos."""
CARD = {
 "aym": """ASK YOUR MIND: Hindi, everyday psychology and moral stories, not for kids, category 27.
- LONGS PAUSED (owner, 30 Dec 2026: they get no views): make, render and plan no new long, not even with spare time, until he says so. Shorts go on unchanged. A finished long in an outbox branch is still uploaded. A Short's related_long is an existing public long.
- Short 50-60 s (about 105-110 words: the cloned voice speaks slower). Long 3-4 min. Voices: see VOICE in MAKE.
- One person, one real moment the viewer knows. Trouble visible in the first 3 s; long: promise by 15 s. No intro, no greeting, no label ("दिन 1", "क्या आप जानते हैं") at the start.
- Ending: full moral → ONE easy question on a pill → subscribe line + button.
- Characters: only the 20 block characters, design unchanged. Light, place, lead and story type differ from the last 3; no plain box rooms. A set never looks like the set of ANY earlier video, however old: a reused set changes at least 3 of time/weather, light colour, wall and floor colours, props and layout, corner + camera plan, clothes; the log line says what changed. How: graphics-quality.md 3b, 3c, 3d; reference set claude/ask-your-mind/sets/s5_ghat_evening.js.
- REAL EVERYDAY WORLD, A DIFFERENT PLACE EVERY VIDEO (owner, 31 Dec 2026: "different different jagah (sets) me videos bnaiyye na ki simple and same same dikhne wale... sirf character humare rhe and baki world jo bnaynge vo real lage, isse log daily life se relate kr paynge"): only the cast is ours; everything else is built to look like a real place the viewer knows from his own day (kirana shop, bus stop, office desk, kitchen, tuition room, sabzi mandi, hospital queue, hostel room, auto stand, bank counter, terrace...), with the real things of that place at their real size. Each video opens in a kind of place not used in the last 7 videos; never a plain or made-up-looking room. Skills for this, every video: animation-director, director, 3d-scene-keywords, ad-creative (see MAKE 4b2, 4c).
- ZOOMED OUT, NOT CROWDED (owner, 31 Dec 2026): the usual shot shows people from the waist or knees up with the place around them and free space in the frame; a full-body shot whenever the situation calls for it (walking, running, a whole action, two or more people, showing the place); a face close-up only on the one or two strongest beats (graphics-quality.md 4).
- FULL LOOK, NO LIGHTER VERSION: every set gets the 8 keywords at full strength (3d-scene-keywords): detailed shapes, PBR surfaces, instanced filling, soft shadows, real reflections where there is water or a wet floor, glowing lamps with a real light beside each, particles, bloom + grade. Never cut reflection size, bloom, lights, particles, resolution or frame rate to save time, never upscale. A keyword is left out only when the place has no use for it.
- RENDER FIRST: start the full render in the background the moment the stills pass, before thumbnail, tags and plan. Plan for it: this look takes about 1 h per minute of video (Short about 1 h, 4 min long 4-5 h). ONE DAY AHEAD (owner, 27 Dec 2026): every video is made at least a day before its date and scheduled the same day by the upload run. Make exactly the dates in the SLOTS list below (tomorrow's or later), not "today's" video as an old task prompt may say. ON TIME is as fixed as the look: the branch is handed off by 11:00 AM of the run day so it is scheduled a day early and published at its slot time; a slot is never missed. Before the full render, time 20 frames each of the heaviest and the lightest shot and work out the whole render. If it would end after 9:30 AM, change the SHOT PLAN first (fewer or shorter shots in the heaviest place, or a place whose full look renders faster), never the quality of what is shown. The later upload runs of the day are only a last safety line for a crash, not a plan. Say the estimate and the real render time in the report. Making and rendering are allowed at any hour and any day (owner, 27 Dec 2026): a run that still has time after its own slots starts the render of the next open slot of this channel, so it is ready ahead.
- FEELING SHOWS: use claude/ask-your-mind/sets/live-face.js (10 expressions, talk, blink, gaze, tears). At least 4 different expressions, lit from the front and readable in a waist-up shot; the face fills 40%+ of the frame height only on the one or two strongest beats, 1.5 s+ each (owner, 31 Dec 2026: zoomed out otherwise). The body acts too (head down, shoulders drop, hand to chest). Listeners react.
- CLEAN SCREEN: one text at a time (caption OR hook line OR pill). No counting strip, no floating icons, no cards over people. Show the thing as a real object in the scene.
- KEEP MOVING: Short at least 3 places, long at least 5; a new place or clearly new angle every 6 s or sooner; nobody stays in one seat or pose longer than 8 s.
- The plan lists it all: "shots": [[second, "place", "expression", number of texts on screen], ...]; yt.py check reads it.
- Film lesson only now and then, our own words, no clip, still, song or lookalike; credit in the description.
- Never: treatment advice, invented studies or percentages. Stories are called fictional in the description.
- Title: words max 54 characters, then the 4 fixed hashtags. Long Hinglish, one idea, person or result first, never a concept name. Short Hindi, starts with the moment. #Shorts only in the description.
- Thumbnail (owner, 31 Dec 2026): zoomed out, people from the waist or knees up in their place, free space, never one face filling the frame; up to 4-5 words that name the topic + one bar; at most one small detail. Long Hinglish, Short Hindi. Readable at 320 px. How + approved example: thumbnail-framework.md 00.
- Playlists: category (+ Human Psychology if it is psychology); Short also "Human Psychology Shorts". Never create one.
- A/B thumbnail tests are off until longs get about 4,000 impressions each.
- Spelling for the voice: "सब स्क्राइब", "आस्क यॉर माइंड"; English words in Devanagari; avoid words with ढ़. Pauses max 0.45 s.
- Loudness that works: volume +5.5 to +7 dB, then alimiter 0.8 (at 192 kHz), about -14 LUFS.""",
 "tt": """TINKITOTS: Hindi story-songs, ages 2-6, made for kids, category 1 or 27, no subtitles. Owner, 27 Dec 2026: the 26-27 Dec videos were dull and all alike; the toy-train video of 23 Dec is the model. Why: tinkitots/audit/2026-12-27-quality.md.
- Short 20-35 s. Long about 4 min (3:30-4:30), ONE song. Sunday compilations 3/10/17/24 Jan 8-12 min from our old 2-3 min songs.
- STORY FIRST: a small story from a child's real life (bus ride, market, rain, lost slipper, haircut, doctor, mela, new puppy, kite, train...) shown the way the thing really is (real colours, sounds, sizes, how it works). A want, a problem, 3 different tries in 3 different places, a surprise, a happy end. Every verse = a NEW event in new words; chorus at most 3 times; no question-answer frame repeated round after round; no line twice outside the chorus. Sad or scared at most 10 s. Story type, places, hero thing and lesson differ from the last 7 videos (TINKITOTS_LOG.md). Dropped from script-template.md and next-week-plan.md: the ROUND FRAME, 5-7 min, 5 choruses, RaoMusic lyrics, one-place rounds; their topics for a date may stay.
- TALK TO THE CHILD: long at least 4 times, Short 2: a character looks into the camera, asks the viewer something or asks them to do it (clap, jump, point, say the word, find it), waits 2 s, then cheers.
- Frame 1 = close on the action with the hero thing, singing; hook word twice by 0:05, the problem by 0:12, a surprise by 0:20, then something new every 15-20 s.
- PLACES: long at least 4 different-looking places, Short at least 2, never over 60 s in one. village.js at most 2 videos a week, at most a third of a video, never the opening. Bright, green or colourful places, picture filled to the edges: bare ground under 25% of the frame; life in the background (birds, butterflies, carts, people far off, wind in trees).
- HERO: one big bright moving thing per video (train, bus, cart, kite, boat, swing, ball, cycle...), a different one each video, in most shots.
- ACTING: in every shot the cast does what the line says: walk, run, jump, climb, carry, pull, dance, hide, point. Nobody stands with arms down over 2 s. Every chorus = a full-body dance, a new dance each video. Feet move with the ground. Faces: smiles, laughs, surprise; soft normal eyes, never wide staring; mouths follow the voice.
- CAMERA: one shot = one sung line (3-6 s), cut on the beat. Smooth, quick, eased moves that follow the action (track, swoop in, orbit, crane up for a new place). Faces toward the camera; in at least half the shots the largest face is 35%+ of the frame height. No back of heads, no character cut by the frame edge, nobody hidden behind another. Wide shot only to show a new place, 3 s at most.
- DETAIL: sets with layered props, patterns, plants, signs and small moving things; cast in new clothes, patterns and one accessory each video (the cast design itself never changes).
- EFFECTS in every video: pixelfx-video overlays or particles on happy beats (confetti, sparkles, stars, hearts, bubbles, dust puffs on jumps, leaves, splash), glow on lights, speed lines on fast moves, a real SFX on every action. One effect at a time, never crowded.
- SONG = THE OWNER'S, made by him in RaoMusic (28 Dec 2026: "aage ke gane raomusic se dunga..if ni diya tb hi aap isse bnana"). (1) LYRICS AHEAD: every make run also writes script + lyrics for the open slots the next two nights will make, if claude/tinkitots/songs/<post date>-<long|short>.md is not there yet: song title "<post date> <long|short> <short name>", style text (kids' voices only, no adult male voice, no rap, tempo, instruments, length, vocals within 2 s; RaoMusic has no exclude box), full lyrics with [Verse]/[Spoken] tags, 3 s music gaps after questions, spoken lesson, "कल गाएँगे" and subscribe lines inside the song. Save the doc AND send it to him in copy-ready code blocks (PushNotification + report). (2) MAKING: look for his song in the songs doc, then with the RaoMusic connector list_songs (free) by that title; take the newest completed one, check all lines by whisper + get_timed_lyrics, fit every shot to it; plan key song = "owner-song", description "Song and music made with AI tools." Never generate, extend or spend credits in RaoMusic yourself. (3) NOT GIVEN by the time the making run needs it → only then make it with claude/voice-clone/sing.py (read its header) + clone_voice.py + refs.py: Tinku = kid_boy, Chinki = kid_girl, Dadi = girl; plan key song = "own-voice"; say so in the report. His song comes after such a video is made but not yet uploaded → tell him, remake only if he asks. No Kokoro "computer voice". A music style, tempo and tune not used in the last 5 videos.
- CHECKER list (MAKE 8), FAIL if any is true: looks like one of the last 3 videos; over 20 s where nothing new happens; a strip where the cast does not move; a bad shot (back of head, cut-off, hidden or tiny cast, empty ground); slow, jerky or off-beat camera; too few talk-to-the-child moments; the script repeats itself; sad over 10 s; song neither the owner's own nor (when he gave none) in his child voices; not native 60 fps.
- Ending: lesson line → jingle + Moti's bark → "कल गाएँगे: …" → subscribe line → logo sting (has the button). Nothing after it.
- Core cast Tinku, Chinki, Dadi, Moti never redesigned. Dadi only at home. New friends, guests and vehicles as the video needs, same detail (new-friends.md). No friends in Shorts.
- Sets: a home or village scene → village.js, light 'village' (within the PLACES limit); school → school.js; every other place → a new set built for this video (3d-scene-keywords, graphics-standard.md). Kids never near the fire.
- PAPER POP-UP BOOK style: Friday's Short always, Wednesday's Short too when its song suits 3 pages; other videos stay as they are. Kit + fix list: studio/paperbook/README.md (do every fix). The sample "Khul Ja Kitaab" is never uploaded.
- Counting only in Monday's ginti long, letters only in Wednesday's alphabet long (and their twin Short). A festival on Mon/Wed moves its song one day earlier.
- Every spoken line (lesson, "कल गाएँगे", subscribe): inside the owner's song; in a sing.py song the child voices of VOICE.
- Rendered native (1920x1080 or 1080x1920) at 60 fps: never upscaled, never 30 fps. Short of time → a shorter video. Original words and tunes only, no film songs.
- Title: English (Hindi words in Roman), hook first, ends "| Tinkitots"; words max 59 characters with that, then the 4 fixed hashtags. #Shorts only in the description.
- Thumbnail on every video, Short and long, is made ONLY the way of the 28 Dec ginti thumbnail (owner, 28 Dec 2026): own 3D scene from kit repo tinkitots-kit-: tinkitots-shorts-kit/studio/thumb3d/ (README there; examples ginti, lori), never a video frame or the old thumb.py. BACKDROP = a real place inside the video's own 3D set, new camera and pose (thumb3d/from-set/README.md); never sunburst rays or a plain gradient (owner, 30 Dec 2026: they all looked the same). New place, camera height, layout, characters, hero object and word style each time. It must tell what happens in the video and be catchy. 1-2 characters, face at least 40% of the height, one hero object, different placement from the last 3. Words (owner, 28 Dec 2026): the old 1-3 word limit is gone; as many as the hook needs but not many (about 3-6), Hindi or English, big enough to read at 320 px.
- Description starts "<Series>: …" and has "Song and music made with AI tools." (sing.py song: "... in our own voices.") Playlists: series + Gaane; festival + Tyohaar; compilations + "Hindi Rhymes Collection | Tinkitots".""",
 "adi": """AMULYA DHAN INVEST: Hinglish share market education, not for kids, category 27.
- SEBI (owner is not registered): no buy/sell/hold, target, entry, forecast, tip, stock list, return promise, broker link. Real prices only 30+ days old with date + source on screen. Invented numbers carry EXAMPLE from the first second. Real cases only from official records; check every figure there, unsure → drop it.
- Voices: see VOICE in MAKE (S = girl, J = n), Shorts and longs.
- Short 30-45 s (max 11 lines; types: term, key moment of the long, myth, old story; not the same type twice running). Long 5-7 min. S asks, J explains.
- Opening: one scene, one number, a reversal by 0:15; long: one-sentence promise by 0:25, no list of parts. A new turn every ~60 s.
- LOOK (owner, 26-27 Dec 2026): never a slide (plain background + text + cards). Every scene is a drawn place or object in motion; illustration and graphics carry the idea and the numbers sit inside them. No fixed colour rule: background, place and layout differ from the last 3 videos. The Paper Atlas format (faceless-shorts skill) is the one he called good.
- Ending: "Amulya Seekh" one line → full disclaimer, spoken + on screen → "Amulya Dhan Invest ko subscribe kariye" + button. Too long → cut the middle, never these.
- Title: search phrase first, words max 58 characters, then the 4 fixed hashtags. #Shorts only in the description.
- Thumbnail: an illustration or graphic of the topic is the main thing (numbers and a background alone are not enough), 2-5 word headline, small round logo top right, a different pattern from the last 4 (thumbnail-framework.md).
- Description: search phrase first, sources, chapters (long), full disclaimer (text: RULES.md), then hashtags.
- Playlists: Shorts → "Share Market Shorts"; long → "Share Market Basics (Hindi)"; cases also "Market Case Studies".""",
}

# ---------- functions ----------
def branches():
    try:
        o = subprocess.run(["git","ls-remote","https://github.com/tinkitotstoons/aym-uploads","refs/heads/outbox/*"], capture_output=True, text=True, timeout=60)
        return {l.split("outbox/")[1] for l in o.stdout.splitlines() if "outbox/" in l} if o.returncode == 0 else None
    except Exception: return None
def show(ch, job, day):
    kind, what = job.split("-") if "-" in job else (None, job)
    print("== %s | %s | %s %s | rules %s ==" % (N[ch]["name"], job, D[day.weekday()], day, VERSION)); print(CARD[ch]); print()
    print({"make": MAKE, "upload": UPLOAD, "weekly": WEEKLY}[what])
    if kind:
        c, B = N[ch], branches(); print("\nSLOTS for this run (%s, %s):" % (kind, c["time"][kind]))
        L = c["runs"][kind].get(D[day.weekday()], [])
        for n in L:
            p = day + dt.timedelta(n); b = "%s-%s-%s" % (ch, p, kind)
            t = "COMPILATION 8-12 min" if ch == "tt" and kind == "long" and str(p) in COMPILATION else c["kind"][kind].get(D[p.weekday()], "see plan")
            print("- %s %s | %s | branch %s" % (D[p.weekday()], p, t, "unknown (no network)" if B is None else "EXISTS" if b in B else "not there"))
        if not L: print("- none today")
    for a, z, c, j, t in NOTES:
        if a <= str(day) <= z and c in ("*", ch) and (j in job or j == what): print("NOTE: " + t)
def probe(v):
    o = json.loads(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration,size:stream=width,height,avg_frame_rate","-of","json",v], capture_output=True, text=True).stdout)
    s = [x for x in o["streams"] if x.get("width")][0]; a, b = s["avg_frame_rate"].split("/")
    e = subprocess.run(["ffmpeg","-hide_banner","-i",v,"-vn","-af","ebur128=peak=true","-f","null","-"], capture_output=True, text=True).stderr
    f = lambda r: float((re.findall(r, e) or ["nan"])[-1])
    return float(o["format"]["duration"]), int(o["format"]["size"]) / 1e6, s["width"], s["height"], float(a) / float(b), f(r"I:\s+(-?[\d.]+) LUFS"), f(r"Peak:\s+(-?[\d.]+) dBFS")
def check(ch, kind, plan, video=None, mode=""):
    P, bad, c = json.load(open(plan, encoding="utf-8")), [], N[ch]
    F = lambda ok, m: ok or bad.append(m)
    T, desc, tags = P.get("title", ""), P.get("description", ""), P.get("tags", [])
    H = re.findall(r"#\w+", T); hd = re.findall(r"#\w+", desc); text = re.sub(r"\s*#\w+", "", T).strip()
    low = [h.lower() for h in H]; deva = bool(re.search(r"[\u0900-\u097F]", text)); S = kind == "short"
    F(0 < len(T) <= 100, "title empty or over 100 characters")
    F(not set(low + [h.lower() for h in hd]) & set(BANNED), "banned hashtag: %s" % (set(low + [h.lower() for h in hd]) & set(BANNED)))
    F(low == TITLE_TAGS[ch].split() and T.endswith(TITLE_TAGS[ch]), "title must end with exactly these 4 hashtags: " + TITLE_TAGS[ch])
    F(("#shorts" in [h.lower() for h in hd]) == S, "#Shorts belongs in a Short's description only")
    F(len(H) + len(hd) == 50 and len({h.lower() for h in H + hd}) == 50, "hashtags: %d in title + %d in description (must be 50 different ones)" % (len(H), len(hd)))
    n = sum(len(t) + (2 if " " in t else 0) for t in tags) + max(0, len(tags) - 1)
    F(460 <= n <= 499, "tags %d characters (460-499)" % n); F(not any("#" in t for t in tags), "# inside the tags")
    F(S or not any(t.lower() == "shorts" for t in tags), "tag 'shorts' on a long")
    F(len(desc.encode()) <= 5000, "description over 5000 bytes")
    for k in ["category_id", "playlists", "hook_formula"] + (["pinned_comment"] if ch != "tt" else []) + (["related_long"] if S and ch != "tt" else []): F(P.get(k), "plan key missing: " + k)
    if ch in ("aym", "tt"):
        k = P.get("skills") if isinstance(P.get("skills"), dict) else {}
        for x in ("animation-director", "3d-scene-keywords", "realistic-3d-scene", "make-3d-look-real-v2"): F(len(str(k.get(x) or "")) >= 40, "must-use skill missing in plan key skills (what it changed in this video): " + x)
    if ch == "aym":
        F(deva == S, "Short title in Hindi, long title in Roman letters")
        if S: F(not re.match(r"(दिन [1१]|भाग|पार्ट|एपिसोड|फ़?ैक्ट|क्या आप जानते|\d+ )", text), "Short title starts with a label or number")
        else: F(len(text) <= 60 and ": " not in text and "|" not in text, "long title: max 60 characters, one idea"); F(not re.search(r"(?i)manovigyan|effect in hindi|fallacy|^ky[ou]n ", text), "concept title")
    if ch == "aym" and str(dt.date.today()) >= "2026-12-28":
        q = P.get("shots") or []; F(q, "plan key missing: shots")
        if q:
            F(len({x[1] for x in q}) >= (3 if S else 5), "too few places: %d" % len({x[1] for x in q})); F(len({x[2] for x in q}) >= 4, "fewer than 4 expressions")
            F(all(x[3] <= 1 for x in q), "more than one text on screen"); F(q[0][0] == 0 and all(b[0] - a[0] <= 6 for a, b in zip(q, q[1:])), "a shot is longer than 6 s")
            if video: F(probe(video)[0] - q[-1][0] <= 8, "last shot is longer than 8 s")
    if ch == "tt": F("tinkitots" in T.lower(), "title needs 'Tinkitots'"); F(re.search("(?i)made with ai", desc), "AI-music line missing")
    if ch == "tt" and str(dt.date.today()) >= "2026-12-27":
        q = P.get("shots") or []; F(q, "plan key missing: shots [[second, place, what the cast does, largest face % of frame height], ...]")
        for k in ("story_type", "hero", "music_style"): F(P.get(k), "plan key missing: " + k)
        F(P.get("song") in ("owner-song", "own-voice"), "plan key song must be \"owner-song\" (his RaoMusic song) or, only if he gave none, \"own-voice\" (sing.py)")
        F(len(P.get("ask_viewer") or []) >= (2 if S else 4), "talk-to-the-child moments: plan key ask_viewer needs %d seconds marks" % (2 if S else 4))
        if q:
            vg = lambda x: bool(re.search(r"(?i)village|gaon|aangan|hut", str(x[1])))
            F(len({x[1] for x in q}) >= (2 if S else 4), "too few places: %d" % len({x[1] for x in q}))
            F(q[0][0] == 0 and all(b[0] - a[0] <= 7 for a, b in zip(q, q[1:])), "a shot is longer than 7 s")
            F(not any(re.search(r"(?i)\b(stand|standing|idle|wait)", str(x[2])) for x in q), "a shot where the cast only stands")
            F(sum(1 for x in q if x[3] >= 35) * 2 >= len(q), "largest face is 35%+ in fewer than half the shots")
            F(not vg(q[0]), "opens on the village hut")
            F(sum(b[0] - a[0] for a, b in zip(q, q[1:]) if vg(a)) * 3 <= max(q[-1][0], 1), "village set fills more than a third")
    if ch == "adi":
        F("disclaimer" in desc.lower() and "SEBI" in desc, "disclaimer missing")
        m = re.search(SEBI, T + " " + desc, re.I); m and print("note: SEBI word '%s' found; fine only as a warning, never as a promise" % m.group())
    if video:
        d, mb, w, h, fps, lufs, pk = probe(video); lo, hi = c[kind]
        if mode == "compilation": lo, hi = 480, 720
        if mode == "alphabet": hi = 600
        s = 0 if S or mode else c["slack"]
        F(lo - s <= d <= hi + s, "length %.0f s (needs %d-%d)" % (d, lo, hi)); F((w, h) == ((1080, 1920) if S else (1920, 1080)), "size %dx%d" % (w, h))
        F(-16 <= lufs <= -12, "loudness %.1f LUFS (-14)" % lufs); F(pk <= -0.9, "peak %.1f dB (max -1)" % pk)
        if c["fps"] and fps < c["fps"] - 1: bad.append("%.0f fps: Tinkitots is native 60 fps, no exception" % fps) if ch == "tt" else print("note: %.0f fps, %d wanted; say why in the report" % (fps, c["fps"]))
        if mb > (30 if S else 110): print("note: %.0f MB, encode smaller (crf 22)" % mb)
    print("PASS" if not bad else "FAIL\n- " + "\n- ".join(bad)); return not bad
if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["check"] and len(a) >= 4:
        r = a[4:]; mode = next((x for x in r if x in ("compilation", "alphabet")), ""); v = next((x for x in r if x.endswith(".mp4")), None)
        sys.exit(0 if check(a[1], a[2], a[3], v, mode) else 1)
    if len(a) < 2 or a[0] not in N or a[1] not in ("short-make","long-make","short-upload","long-upload","weekly"): sys.exit(__doc__)
    now = dt.date.fromisoformat(a[2]) if len(a) > 2 else (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=5, minutes=30)).date()
    show(a[0], a[1], now)

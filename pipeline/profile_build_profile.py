# -*- coding: utf-8 -*-
"""Writes data/analysis/profile.json. Text only; every id is checked by validate_profile.py."""
import json, pathlib

PROJECT = pathlib.Path(__file__).resolve().parent.parent
OUT = PROJECT / "data" / "analysis" / "profile.json"

P = {}

P["headline"] = (
    "Nothing Jensen Huang said under oath on 3 December 2026 contradicts what he said in his four earlier appearances: "
    "of 211 sworn statements, 19 match his earlier record, 19 shift from it or sit in tension with it (about half of them "
    "narrower wording on China and export policy) and 124 concern matters he had never discussed in them. "
    "The conflicts are inside the testimony itself: two statements that contradict each other, 47 in tension with other "
    "answers given the same day, and 'don't recall' at about six times the rate of any earlier recording, concentrated on "
    "what he knew and when. "
    "His policy views are stable and almost all of them favour NVIDIA commercially (410 of his 704 statements align "
    "with its interest, 55 cut against it); whether any disputed claim is true cannot be settled from his statements "
    "alone."
)

P["caveat"] = (
    "This profile describes patterns in Jensen Huang's recorded speech across five appearances (about 12 hours, 704 "
    "verified statements, 507 question-and-answer exchanges); every finding cites statements or exchanges that can be "
    "played back to the second. It is not a psychological assessment, not a finding of fact or law on any matter in "
    "dispute before Congress or regulators, and not his whole public record. Consistency is not truth: a statement with "
    "nothing against it here may still be wrong, and senators' accusations and press reports quoted at the hearing are "
    "not treated as evidence, only his own words are."
)

# ------------------------------------------------------------------ verdicts
P["verdicts"] = [
    {
        "q": "Is he a liar?",
        "a": "On this record, not shown: no sworn statement contradicts anything he said in the four earlier recordings, "
             "but his sworn account conflicts with itself in specific places, he repeatedly could not recall what he "
             "knew and when, and statements alone cannot establish whether any disputed claim is true.",
        "basis": (
            "Reviewers read 788 closely related pairs of statements in context and found no sworn statement that "
            "contradicts or reverses an earlier one: of 211, 19 match his earlier record, 19 shift from it or sit in "
            "tension with it, and 124 cover subjects (Megaspeed, smuggling, his own conduct) that never came up in the "
            "four earlier appearances and so have nothing to be compared with. "
            "Inside the hearing, two statements contradict each other (that no red flags were ever raised from NVIDIA's "
            "work with Megaspeed, and that NVIDIA stopped shipping to Megaspeed after it would not let staff inspect "
            "boxes), 47 more are in tension with other answers given the same day, and several answers changed while he "
            "was being questioned. "
            "He answered that he could not recall or did not know 26 times in 245 answers; phrases of non-recollection "
            "occur 4.4 times per 1,000 of his words in the hearing against 0.1 to 0.7 in the earlier recordings, and 27 "
            "of his 37 recorded non-answers concern what he knew and when. "
            "He also made 36 statements against his own interest under oath, among them that computers with NVIDIA "
            "chips are being smuggled and that NVIDIA has no system for knowing its end users. "
            "Where his sworn and earlier accounts overlap they agree, or the sworn version is narrower or in tension "
            "without contradicting, so this record shows neither that he lied before nor that his testimony is true; "
            "consistency is not truth."
        ),
        "for": [
            "Megaspeed red flags: he told Sen. Kennedy 'No red flags from our work with Megaspeed was ever raised' "
            "(senate-s087), after telling Sen. Rounds that Megaspeed would not let NVIDIA inspect boxes and was put on "
            "the no-ship list (senate-s050). Kennedy was asking about the approach to him personally, so he may have "
            "meant something narrower.",
            "Smuggling: 'regretfully i do believe that computers are being smuggled with our chips in it' (senate-s020), "
            "and later 'I still have great confidence that NVIDIA chips are not being diverted' (senate-s192); he "
            "separates NVIDIA's own sales from what happens downstream.",
            "The no-sell reason: given to Sen. Rounds as his 'only recollection' (senate-s054); he then told Sen. "
            "Ricketts he had learned it since the House hearing days earlier (senate-s155).",
            "Federal inquiries: 'Not to my knowledge' on Justice Department investigations (senate-s065), later 'We "
            "have questions from the DOJ' (senate-s204); 'investigations that we are part of' (senate-s209) became "
            "'No, NVIDIA is conducting' (senate-s210).",
            "Against his earlier words: in March he said everything that could put NVIDIA in harm's way 'I've told "
            "somebody' (lex-s088); under oath, 'I did not volunteer my affairs to the board of directors or the company' "
            "(senate-s152). Reviewers rated this a tension, not a contradiction: the March remark was about business "
            "risks.",
        ],
        "against": [
            "None of the 211 sworn statements contradicts or reverses anything in the Rogan, GTC, Fridman or Patel "
            "recordings. Of the 114 pairs of a sworn and an earlier statement that reviewers judged to be about the "
            "same thing, 89 were rated consistent or a refinement and 25 a tension or shift.",
            "Where he moved on China he narrowed, he did not reverse: 'any marginal sales' in April (dwarkesh-s110) "
            "became previous-generation technology only under oath (senate-s133).",
            "36 sworn statements against his own interest: infidelity and a code-of-conduct violation (senate-s016, "
            "senate-s086), smuggling occurring (senate-s020), no system for knowing end users (senate-s195), no "
            "counter-intelligence policy (senate-s162).",
            "He interrupted a question to disclose that NVIDIA has questions from the Justice Department (senate-s204) "
            "and, asked directly, disclosed the Vice President's offer of assurances to his board (senate-s066).",
            "His Megaspeed position was worded the same way for every senator: a belief, plus site visits that 'found "
            "no evidence', never an assertion of fact that nothing was diverted (senate-s011, senate-s032, senate-s079, "
            "senate-s156).",
        ],
        "evidence": ["senate-s087", "senate-s050", "senate-s204", "senate-s195", "senate-s020", "senate-s192",
                     "senate-s054", "senate-s155"],
    },
    {
        "q": "Is he principled?",
        "a": "In part: the principles he states about technology and country are held the same way in every room, sworn "
             "or not, and each also favours NVIDIA; the candour he describes as a personal rule sits uneasily with his "
             "sworn account of what he did not tell his board, his spokesman or the government.",
        "basis": (
            "The principles that hold across the recordings are that America gets the best chips first and most, that "
            "the world should build on American technology, that NVIDIA does not raise prices when supply is short, and "
            "that it deals with partners on trust. "
            "As he states them, none has cost NVIDIA anything, and 410 of his 704 statements align with its commercial "
            "interest against 55 that cut against it. "
            "He told Lex Fridman that everything he feels could put anybody in harm's way he has told to someone able "
            "to act; under oath he said he did not volunteer his affairs to the board, did not tell his spokesman, and "
            "did not report a relationship with a Megaspeed executive under his security clearance (the earlier remark "
            "was about business risks, and he testified that the relationship raised no red flag for him). "
            "He did resign over the code-of-conduct breach before the board asked, and under oath he kept his "
            "'different views' on China policy instead of disowning them. "
            "Asked under oath for his own view on contested moral and policy questions, he returned them to the "
            "government."
        ),
        "for": [
            "The same thesis sworn and unsworn: America first and most, the world on American technology "
            "(dwarkesh-s130, senate-s005, dwarkesh-s072, senate-s004).",
            "Says NVIDIA never sells to the highest bidder and honours a quoted price when demand surges "
            "(dwarkesh-s057, dwarkesh-s058); three decades with TSMC without a contract (lex-s062).",
            "Resigned over his code-of-conduct violation before the board meeting began, and says he takes full "
            "responsibility (senate-s086, senate-s154, senate-s017).",
            "Told Sega's chief executive the technology did not work and the money would most likely be lost "
            "(jre-s070, jre-s072); calls not funding Anthropic early 'my miss' (dwarkesh-s036).",
            "Kept his dissent under oath ('I have different views on that policy') while promising to comply "
            "(senate-s095).",
        ],
        "against": [
            "Stated habit: tell someone everything that could put anybody in harm's way (lex-s089). Sworn account: did "
            "not volunteer his affairs to the board (senate-s152), had not told his spokesman (senate-s039), did not "
            "report the relationship under his clearance (senate-s100).",
            "Tells with approval how he told TSMC he had 'a lot of customers' when he had one, and did not volunteer "
            "that NVIDIA lacked the money (jre-s081, jre-s086).",
            "No personal view under oath on whether NVIDIA should sell to China ('Only if the U.S. government "
            "determines'), on Department of War review of chip exports, or on whether China is committing genocide "
            "('It is for the government to decide') (senate-s132, senate-s190, senate-s171).",
            "'Any marginal sales' are beneficial, he told Patel, without naming a sale that should not be made "
            "(dwarkesh-s110); the concern about sending China compute was met with 'So what?' (dwarkesh-s119).",
            "Allocation is 'first in, first out' in one answer and U.S. labs get 'the first chance to buy' in another, "
            "in the same interview (dwarkesh-s055, dwarkesh-s097).",
        ],
        "evidence": ["dwarkesh-s130", "senate-s005", "senate-s086", "senate-s152", "lex-s089", "senate-s039",
                     "jre-s081", "senate-s171"],
    },
    {
        "q": "Does his story change with the room?",
        "a": "The facts and the core thesis mostly stay the same; what changes is how certain he sounds, what he "
             "emphasises and whether he will give a personal view at all.",
        "basis": (
            "His life story, NVIDIA's moat, his argument about jobs and his case for American technology leadership are "
            "told the same way to Joe Rogan, a keynote audience, Lex Fridman, Dwarkesh Patel and the Senate. "
            "The register moves: he used absolute terms 6.9 to 8.0 times per 1,000 words in the four earlier "
            "appearances and 3.8 under oath, and 84 of his 90 keynote statements serve NVIDIA's interest against 100 of "
            "211 in the hearing. "
            "On China, the April position (any marginal sale helps; export controls have 'turned out badly') became "
            "under oath previous-generation chips only, and only if the government allows, with the new export rule 'a "
            "step in the right direction'. "
            "Forecasts are largest in friendly rooms: 'at least $1 trillion' of demand in the keynote, $3 trillion of "
            "revenue possible with Fridman, and 'we've achieved AGI', narrowed within two minutes. "
            "Reviewers classed the sworn changes as shifts and tensions, not reversals."
        ),
        "for": [
            "China sales: 'of course, we're going to send them compute. So what?' to Patel (dwarkesh-s119); under oath, "
            "'Only if the U.S. government determines that it is policy to do so', and previous-generation technology "
            "only (senate-s132, senate-s133).",
            "Export controls: 'a policy mistake' that has 'turned out badly for the United States' in April "
            "(dwarkesh-s133, dwarkesh-s134); under oath NVIDIA only explains 'unintended consequences' and the new rule "
            "is a step in the right direction (senate-s190, senate-s127).",
            "Older chips: 'plenty good' for training models when arguing that controls cannot hold China back "
            "(dwarkesh-s081); 'far inferior' under oath when arguing they can be sold worldwide (senate-s180). Both can "
            "hold if weaker chips suffice in bulk.",
            "Succession: 'I don't believe in succession planning' to Fridman (lex-s124); under oath, the board 'is "
            "serious about succession planning' (senate-s104).",
            "Certainty: 'I say hope because I'm not sure' with Rogan (jre-s051); 'at least $1 trillion' of demand in "
            "the keynote (gtc-s036); $3 trillion of revenue possible, 'of course yes', and 'I think we've achieved AGI' "
            "with Fridman (lex-s079, lex-s104); agents 'aren't good enough' with Patel (dwarkesh-s003).",
        ],
        "against": [
            "The moat is the CUDA installed base in every room (jre-s079, gtc-s003, lex-s065, dwarkesh-s021).",
            "America first and most, and the world on the American stack: said to Patel and repeated under oath "
            "(dwarkesh-s074, dwarkesh-s072, senate-s005, senate-s004).",
            "Jobs: the same job-versus-task argument and radiologist example to Rogan, Fridman and Patel, with the "
            "same concession when pressed (jre-s042, lex-s115, dwarkesh-s127).",
            "Biography and the fear-of-failure self-portrait are unchanged from Rogan to the Senate (jre-s116, "
            "jre-s094, senate-s001).",
            "Trump administration: the standing access he described to Rogan matches the calls and offers he "
            "described under oath (jre-s007, senate-s066).",
        ],
        "evidence": ["dwarkesh-s119", "senate-s132", "dwarkesh-s072", "senate-s004", "dwarkesh-s081", "senate-s180",
                     "lex-s124", "senate-s104"],
    },
    {
        "q": "How does he behave under oath and under pressure?",
        "a": "Under oath he is courteous, brief and hedged: he frames key denials as beliefs and often cannot recall "
             "what he knew or when, yet answers directly about the President and his personal conduct; under unsworn "
             "pressure from Dwarkesh Patel he argued back and attacked the premise instead.",
        "basis": (
            "He gave direct answers to 42% of the senators' questions he had a chance to answer and to 39% of Patel's, "
            "against 74% with Rogan and 79% with Fridman. "
            "The two kinds of pressure produced opposite styles: with Patel, 14 deflections, counter-questions and no "
            "'don't recall' at all; in the hearing, 26 answers that he did not recall or know, 33 deflections, and "
            "formal courtesy even toward senators who mocked him. "
            "In the hearing his directness followed the subject: 21 of 29 answers about the Trump administration were "
            "direct, against 18 of 59 on smuggling and Megaspeed. "
            "Absolute language fell to 3.8 per 1,000 words from 6.9 to 8.0 elsewhere, and he said 'I' more often than "
            "in any other recording. "
            "He pushed back quickly on a few specific accusations and apologised for his personal conduct in his "
            "opening statement."
        ),
        "for": [
            "Non-recall on the internal timeline: when he learned of the stop-ship, whether or when Commerce was told, "
            "whether anyone vetted Alice Huang (senate-s051, senate-s055, senate-s161, senate-s090).",
            "Yes-or-no questions answered with something else: 'I made statements that were truthful' (senate-s028); "
            "'I did not volunteer my affairs' when asked whether he gave the board false information (senate-s152, "
            "senate-q194); 'It is more nuanced than that' (senate-q164).",
            "Decisions placed with others: the stop-ship with his general counsel, the clearance forms with 'somebody "
            "in the company', non-disclosure with his attorneys (senate-s050, senate-s098, senate-s100).",
            "Questions left unanswered without a refusal: whether he phoned Secretary Lutnick about Megaspeed "
            "(senate-s091); whether he discussed the stop-ship with Alice Huang (senate-q192).",
            "With Patel: asked to acknowledge a security cost of selling to China, he answered with the commercial "
            "cost of not selling and called the argument one from 'extremes' (dwarkesh-q064, dwarkesh-s109).",
        ],
        "against": [
            "Direct admissions on personal conduct: 'I was unfaithful to my wife', 'yes sir I did' (senate-s016, "
            "senate-s083); dates of the relationship given when asked (senate-s074).",
            "Short, categorical answers about the President: two calls, one from the Vice President, the offer to the "
            "board, and 'Not one time' on whether the President ever mentioned investing in NVIDIA (senate-s061, "
            "senate-s066, senate-s068).",
            "Concessions to narrow factual questions: remote access makes 'largely no difference' from possession "
            "(senate-s137); 'We don't have a system' for knowing end users (senate-s195).",
            "Stayed formally courteous under mockery; firm, specific pushback where he disputed a fact: the "
            "million-dollar dinner, 'your misunderstanding' on Singapore, 'a non-public agreement' (senate-s072, "
            "senate-s175, senate-s163).",
            "Corrected himself toward disclosure in real time: 'We have questions from the DOJ' (senate-s204).",
        ],
        "evidence": ["senate-s051", "senate-s028", "senate-s016", "senate-s061", "senate-s137", "senate-s091",
                     "dwarkesh-s109", "senate-q194"],
    },
    {
        "q": "Whose interests do his positions serve?",
        "a": "NVIDIA's, on almost every policy question, and he says openly that he counts NVIDIA's sales as America's "
             "interest; the statements that cut against NVIDIA are admissions about his conduct and its controls, not "
             "policy positions.",
        "basis": (
            "Of 704 statements, 410 align with NVIDIA's commercial interest, 239 are neutral and 55 cut against it; in "
            "the keynote the split is 84, 6 and none. "
            "Each policy he argues for repeatedly would raise NVIDIA's sales or lower its obligations: sell older chips "
            "to China, rebalance export controls, treat smuggling as a downstream problem shared with government, keep "
            "models open, expand energy supply, and discount warnings about AI risk and job loss. "
            "He does not hide the link: he asks to be counted as 'part of the United States', says NVIDIA's taxes fund "
            "the military, and calls conceding China 'a disservice to our national security'. "
            "Of the 55 statements against interest, 36 were made under oath and concern his conduct and NVIDIA's "
            "compliance gaps; the earlier ones are business mistakes he recounts and brief concessions on jobs and "
            "China. "
            "The one rule he states that could limit NVIDIA's sales, America first and most, he says is already the "
            "case."
        ),
        "for": [
            "China: asked to acknowledge the security cost of selling, he answered with the commercial cost of not "
            "selling, conceding 'the second largest market in the world' (dwarkesh-s123, dwarkesh-s104, senate-s139).",
            "Export controls: 'a policy mistake'; regulation should be 'more balanced so that Nvidia can win around the "
            "world' (dwarkesh-s133, dwarkesh-s099).",
            "Enforcement: leakage happens 'somewhere down the road' from NVIDIA's customers, and no company alone can "
            "stop it (senate-s038, senate-s010).",
            "Critics recast as self-interested or fearful: controls are 'all for the benefit of one company'; 'the "
            "doomers' are doing the country 'a disservice' (dwarkesh-s117, dwarkesh-s010, dwarkesh-s126).",
            "A military question answered with revenue: more sales mean more tax to fund the U.S. military "
            "(senate-s179, lex-s083).",
        ],
        "against": [
            "Conceded that NVIDIA's chips can strengthen a military and its intelligence services (senate-s131) and "
            "that it would be 'not good' if China built a Mythos-class model first on NVIDIA hardware (dwarkesh-s092).",
            "Conceded control gaps that invite regulation: no end-user system, remote access equal to possession, a "
            "new rule that needs chip-location monitoring to work (senate-s195, senate-s137, senate-s127).",
            "Gave a qualified yes, softened within four answers, to refusing sales to data-centre customers that take "
            "tax incentives (senate-s191, senate-q259).",
            "Accepts that a worker whose job is a single task will be replaced (jre-s047, lex-s115).",
            "Says America should get the newest chips first and most, a limit on foreign sales, though he adds 'it is "
            "the condition today' (senate-s005, senate-s168).",
        ],
        "evidence": ["dwarkesh-s123", "dwarkesh-s098", "senate-s179", "senate-s131", "senate-s195", "dwarkesh-s117",
                     "lex-s083", "jre-s047"],
    },
]

# ------------------------------------------------------------------ character
P["character"] = [
    {
        "trait": "Consistency of his account",
        "rating": "mixed",
        "assessment": (
            "Across rooms and across a year his account of his life, his company and his policy thesis is stable, and "
            "nothing he swore to contradicts an earlier recording. Within the hearing his account of Megaspeed, of "
            "federal inquiries and of the legal advice he received does not hold together at every point: reviewers "
            "recorded one contradiction, two reversals and 32 tensions inside the testimony. The record shows where his "
            "statements conflict; it cannot show which version is accurate."
        ),
        "for": [
            "None of 211 sworn statements contradicts an earlier appearance; 19 match one, for example on the American "
            "tech stack (dwarkesh-s072, senate-s004) and the lost China market (dwarkesh-s116, senate-s182).",
            "Megaspeed position worded the same for Scott, Warren, Crapo, Rounds, Van Hollen and Ricketts: a belief, "
            "plus 'no evidence' from site visits (senate-s025, senate-s027, senate-s032, senate-s047, senate-s079, "
            "senate-s156).",
            "Singapore reporting change explained the same way to Sen. Scott and, more than two hours later, to Sen. "
            "Alsobrooks (senate-s022, senate-s176).",
            "The CUDA bet told the same way to Rogan, the keynote, Fridman and Patel, with only the round numbers "
            "differing (jre-s123, gtc-s005, lex-s008, dwarkesh-s043).",
        ],
        "against": [
            "'No red flags' against the refused box inspection and the no-ship listing (senate-s087, senate-s050).",
            "Believes computers with NVIDIA chips are being smuggled, and has 'great confidence' NVIDIA chips are not "
            "being diverted (senate-s020, senate-s192).",
            "His 'only recollection' of the no-sell reason turned out to be days old (senate-s054, senate-s155).",
            "'We don't have a system' for knowing end users, then 'we are aware of our customers customers customers' "
            "(senate-s195, senate-s197).",
            "In the Patel interview: China's compute is 'enormous' and the U.S. has 'a hundred times more' "
            "(dwarkesh-s075, dwarkesh-s096); China can make the chips itself and buys NVIDIA's because they are better "
            "(dwarkesh-s113, dwarkesh-s114).",
        ],
        "evidence": ["senate-s087", "senate-s050", "senate-s020", "senate-s192", "senate-s004", "dwarkesh-s072",
                     "senate-s032", "dwarkesh-s075", "dwarkesh-s096"],
    },
    {
        "trait": "Candour under pressure",
        "rating": "mixed",
        "assessment": (
            "He is direct when the subject is his personal conduct or a specific accusation he rejects, and he "
            "sometimes volunteers facts that hurt him. He is not direct about what he knew, when he knew it, or whether "
            "earlier statements to his spokesman, his board and the public were true: those questions drew beliefs, "
            "non-recall or an answer to a different question. Under unsworn pressure from Patel he never claimed poor "
            "memory; he disputed the premise."
        ),
        "for": [
            "Admitted infidelity, a sexual relationship with a Megaspeed executive and an affair with a senior employee "
            "in his opening statement and in one-line answers (senate-s016, senate-s074, senate-s083).",
            "Interrupted Sen. Warren to say 'We have questions from the DOJ' (senate-s204).",
            "Told Sen. Ricketts he learned the stop-ship reason only since the House hearing (senate-s155).",
            "Conceded 'We don't have a system' for knowing end users, and no counter-intelligence policy that he "
            "knows of (senate-s195, senate-s162).",
            "Told Patel that not backing Anthropic early was his own miss and sent Anthropic to other backers "
            "(dwarkesh-s036, dwarkesh-s040).",
        ],
        "against": [
            "Would not say yes or no to whether his earlier public claim to have counted every Megaspeed chip was true "
            "(senate-s028, senate-s029).",
            "Asked whether he gave the board false information, answered that he 'did not volunteer' his affairs and "
            "that the board 'did not ask me directly until recently' (senate-s152, senate-s153).",
            "Asked whether his spokesman's public statement was true, answered 'I did not share that I had sex with "
            "Alice' (senate-s039).",
            "26 answers rated as non-recall or not knowing, concentrated on Megaspeed, Commerce and his security "
            "clearance (senate-s051, senate-s161, senate-s098).",
            "Key denials framed as belief: 'It is my belief', 'I do not believe' (senate-s011, senate-s025).",
        ],
        "evidence": ["senate-s016", "senate-s204", "senate-s155", "senate-s028", "senate-s152", "senate-s039",
                     "senate-s011", "dwarkesh-s036"],
    },
    {
        "trait": "Accountability",
        "rating": "mixed",
        "assessment": (
            "He accepts responsibility in general terms and for his personal conduct, and he resigned over it. For "
            "specific operational decisions he points elsewhere: the stop-ship to his general counsel, his clearance "
            "forms to 'somebody in the company', non-disclosure to his attorneys, diversion to his customers' "
            "customers, and his own lapses to habits formed when NVIDIA made video-game chips. He did not say that his "
            "earlier assurances about diversion had been wrong."
        ),
        "for": [
            "'I take full responsibility for these mistakes, and I'm deeply sorry' (senate-s017); 'I'm accountable for "
            "that' (senate-s113).",
            "Resigned over the code-of-conduct violation; says the board did not ask him to (senate-s086, senate-s154).",
            "'I should have been more careful' and 'I should have changed my habits over the years' (senate-s088, "
            "senate-s093).",
            "Names his own business errors: three wrong technology choices, the Anthropic miss, a stock price he says "
            "he tanked with CUDA (jre-s068, dwarkesh-s036, jre-s123).",
            "Put security under himself: chief security officer reporting to him, a chief compliance officer, a board "
            "oversight committee (senate-s019, senate-s009).",
        ],
        "against": [
            "The stop-ship was his general counsel's decision, which he says he learned of later and cannot date "
            "(senate-s050, senate-s051).",
            "Clearance forms filled in by someone else; non-reporting explained by attorneys' advice that he later "
            "said came after the press story (senate-s098, senate-s100, senate-s143).",
            "Gaps in recall explained by scale: 'NVIDIA is a very large company with many things going on' "
            "(senate-s151).",
            "Diversion placed 'somewhere down the road' from NVIDIA's customers (senate-s038); Megaspeed described as "
            "'a customer of a customer' (senate-s122).",
            "Asked whether his confidence in NVIDIA's controls had been overstated, did not say (senate-q266); told "
            "another senator he is 'a better CEO going forward' (senate-s189).",
        ],
        "evidence": ["senate-s017", "senate-s086", "senate-s088", "senate-s050", "senate-s151", "senate-s038",
                     "senate-s143", "senate-s113", "senate-q266"],
    },
    {
        "trait": "Loyalty, and to whom",
        "rating": "strong",
        "assessment": (
            "His loyalty runs first to NVIDIA and the people who built it, and he treats that as loyalty to the United "
            "States: NVIDIA is 'an American company' and, as he put it to Patel, part of the United States. He is loyal "
            "in speech to President Trump, whom he praised unprompted to Rogan and did not criticise under oath, and he "
            "vouched for his general counsel on conduct he said he was not aware of. Where loyalty required disclosure, "
            "to his board and his spokesman, he says he did not make it."
        ),
        "for": [
            "Turned down an offer to run TSMC because NVIDIA was 'my sole responsibility' (lex-s063, lex-s064).",
            "'Tim Teeter complied with export control laws', said of his general counsel about conduct he said he was "
            "not aware of (senate-s129, senate-s130).",
            "'He is my president' and 'We want him to succeed' (jre-s100); under oath, the President 'believes that I'm "
            "the right CEO for NVIDIA' (senate-s108).",
            "An immigrant's gratitude: 'It's hard not to love this country' (jre-s119, senate-s001).",
            "Says NVIDIA makes sure U.S. labs are the first to hear about and the first to be able to buy its newest "
            "technology (dwarkesh-s097).",
        ],
        "against": [
            "Did not volunteer his affairs to the board or the company, and his spokesman spoke publicly without the "
            "facts (senate-s152, senate-s039).",
            "Company and country are never set against each other in his account: asked whether China sales help or "
            "harm the U.S. in a military race, he answered with the tax revenue that sales generate (senate-s179).",
            "Did not adopt the administration's public statement clearing him: 'It is a statement made by them. It is "
            "their assessment' (senate-s207).",
        ],
        "evidence": ["lex-s064", "senate-s130", "jre-s100", "senate-s108", "jre-s119", "dwarkesh-s098", "senate-s002",
                     "senate-s152", "senate-s179", "senate-s207"],
    },
    {
        "trait": "Humility versus grandiosity",
        "rating": "mixed",
        "assessment": (
            "He presents himself through failure, luck and the people who rescued him, and turns compliments aside. He "
            "also makes very large claims for himself and NVIDIA and, when contradicted, offers his own authority as "
            "the evidence. The first register appears when he is praised, the second when he is selling or challenged."
        ),
        "for": [
            "'All three choices were wrong'; 'somebody who didn't know what was going on, actually did it wrong' "
            "(jre-s068, jre-s098).",
            "Credits luck for noticing AlexNet and 'many friends that are on the board' for his chances (jre-s061, "
            "jre-s122).",
            "Calls his 60 direct reports 'superhuman' and himself 'lower on the intelligence curve' (lex-s119, "
            "lex-s121).",
            "'The company doesn't need me to be a genius' (jre-s099); admits saying things in public that seem less "
            "sensible later (lex-s093).",
            "Under oath: 'I've made deep personal mistakes' (senate-s188).",
        ],
        "against": [
            "'A once-in-a-humanity experience'; NVIDIA is 'one of the most consequential companies in the history of "
            "companies' (lex-s123, jre-s128).",
            "'You're not talking to somebody who woke up a loser' (dwarkesh-s107); 'I'm telling you what it is' in "
            "place of figures (dwarkesh-s084).",
            "Says wealth and fame have not made humility harder (lex-s098) and describes himself as 'humble about "
            "everything' (lex-s097).",
            "Asked under oath why the public should have confidence in him: 'I will take the company to new heights' "
            "(senate-s189).",
            "Told a senator the Singapore disclosure was changed to address 'precisely your misunderstanding' "
            "(senate-s175).",
        ],
        "evidence": ["jre-s068", "jre-s098", "lex-s121", "jre-s099", "senate-s188", "lex-s123", "dwarkesh-s107",
                     "lex-s097", "senate-s189"],
    },
    {
        "trait": "Discipline and work ethic",
        "rating": "strong",
        "assessment": (
            "By his own description he works every waking hour, reads thousands of emails a day and has been driven by "
            "fear of failure for 33 years; nothing in the record contradicts that. His sworn testimony marks the limits "
            "of that vigilance: he learned of his own company's stop-ship decision after the fact, did not check his "
            "clearance records between two hearings, and says his security habits did not change in 25 years of travel "
            "to China."
        ),
        "for": [
            "'I work seven days a week. Every moment I'm awake' (jre-s097); up at four, reading email for hours, every "
            "day (jre-s112).",
            "'Several thousand emails a day' (jre-s111); the only way to stay alert is 'paying attention' himself "
            "(jre-s110).",
            "'30 days from going out of business', a phrase he says he has used for 33 years (jre-s092).",
            "Breaks problems into tasks and tells himself to 'stop crying about it' (lex-s087, lex-s092).",
            "Twenty years of investment in CUDA 'while losing money most of that time' (dwarkesh-s043, gtc-s005).",
        ],
        "against": [
            "Did not check his security-clearance records after being asked about them at the House hearing "
            "(senate-s159).",
            "'My habits did not change' over 25 years of visiting China (senate-q100, senate-s093).",
            "Could not say when he learned of the stop-ship, when Commerce was told, or whether NVIDIA settled with "
            "the SEC in 2022 (senate-s051, senate-s055, senate-s173).",
            "The close attention he described to Rogan sits beside 'NVIDIA is a very large company with many things "
            "going on' as his explanation of gaps in recall; reviewers rated this a mild tension (jre-s111, "
            "senate-s151).",
        ],
        "evidence": ["jre-s097", "jre-s111", "jre-s112", "jre-s092", "lex-s087", "dwarkesh-s043", "senate-s159",
                     "senate-s093", "senate-s151"],
    },
    {
        "trait": "Judgment about commercial and technical risk",
        "rating": "strong",
        "assessment": (
            "As he tells it, NVIDIA's history is a series of large bets taken with open eyes and held through years of "
            "cost: CUDA, deep learning from 2012, a new architecture every year. He describes re-checking his "
            "assumptions continuously and briefing suppliers years ahead. The record's reservation is that he names no "
            "open risk and no downside case when asked."
        ),
        "for": [
            "Put CUDA on every GeForce knowing gross margins would 'get crushed', after making the bet clear to the "
            "board (lex-s008, lex-s012); held it for 20 years (dwarkesh-s043).",
            "With about $1 million left, spent half on an emulator to test a chip before production (jre-s080).",
            "Keeps asking 'were you wrong yesterday are you still right'; pursues a prediction only while its "
            "assumptions hold (jre-s104, lex-s096).",
            "'Prefetching the bottlenecks years in advance' through supplier investments (dwarkesh-s009, lex-s035).",
            "Calls the missed Anthropic investment his own misjudgment and says he changed course with OpenAI "
            "(dwarkesh-s036, dwarkesh-s051).",
        ],
        "against": [
            "Asked what worries him, lists risks already dealt with ('I checked it off') and names none still open "
            "(lex-s036, lex-q013).",
            "Forecasts stated as certainties: 'inevitable', 'absolutely certain', compute that 'will be consumed' "
            "(lex-s073, lex-s078, gtc-s042).",
            "Supply bottlenecks keep him up 'all the time' and, minutes later, do not worry him (lex-s032, lex-s038).",
            "Five customers are 60% of the business, presented in the next breath as diversity and resilience "
            "(gtc-s041, gtc-s043).",
        ],
        "evidence": ["lex-s008", "lex-s012", "dwarkesh-s043", "jre-s080", "jre-s104", "dwarkesh-s009", "lex-s036",
                     "lex-s073", "gtc-s041"],
    },
    {
        "trait": "Judgment about security and personal risk",
        "rating": "weak",
        "assessment": (
            "By his own sworn account he did not treat himself or NVIDIA as a security target until late: he saw no "
            "red flag in a relationship that continued while he knew the other party's company was under Commerce "
            "Department investigation, does not know of any vetting, and says NVIDIA had no counter-intelligence "
            "policy. He says so himself ('I should have been more careful') and has since created security, compliance "
            "and intelligence roles. He still states 'great confidence' that NVIDIA chips are not diverted while "
            "conceding NVIDIA has no system for knowing end users."
        ),
        "for": [
            "Says NVIDIA began to see around 2024-2025 that the government expects more than legal compliance "
            "(senate-s116, senate-s037).",
            "Began building an internal intelligence team about a year and a half before the hearing (senate-s115).",
            "Now: a chief security officer reporting to him, a chief compliance officer, a board oversight committee "
            "(senate-s019, senate-s009).",
            "Denies giving Alice Huang sensitive information or unsupervised access to his devices (senate-s014, "
            "senate-s092).",
        ],
        "against": [
            "Aware of the Commerce investigation into Megaspeed from 2024; relationship with its executive from late "
            "2024 to about early 2026; 'It did not raise a red flag' (senate-s046, senate-s074, senate-s089).",
            "'I don't know if anybody vetted her' (senate-s090); no policy for foreign-intelligence risk to executives "
            "that he knows of (senate-s162).",
            "Did not report the relationship under his clearance; recalls a video, not a briefing (senate-s100, "
            "senate-s099).",
            "NVIDIA was 'delighted' that Alibaba was a Megaspeed customer (senate-s125); it is learning of Megaspeed's "
            "affiliates 'through media reports' (senate-s080).",
            "Did not see NVIDIA's place in geopolitics clearly 'until recently', by his opening statement "
            "(senate-s018).",
        ],
        "evidence": ["senate-s089", "senate-s046", "senate-s090", "senate-s162", "senate-s088", "senate-s018",
                     "senate-s115", "senate-s019", "senate-s192"],
    },
    {
        "trait": "How he treats the people who work for him",
        "rating": "mixed",
        "assessment": (
            "In his own words he leads 60 direct reports as a group, reasons aloud in front of them, praises them as "
            "better than himself, and avoids sudden reorganisations and mass layoffs. He also says he has often decided "
            "already and uses those sessions to shape their beliefs until there is full buy-in. Under oath he admitted "
            "an affair with a senior employee in breach of the code of conduct, and that his spokesman made a public "
            "statement without facts he had withheld."
        ),
        "for": [
            "No one-on-ones: 'We present a problem and all of us attack it' (lex-s005).",
            "Calls his staff 'superhuman' and his team 'extraordinary', and hopes to keep them all (lex-s119, "
            "senate-q130).",
            "'I never do things that way': no sudden manifestos, big layoffs or sweeping reorganisations (lex-s015).",
            "Invites correction: the more vulnerable the leader, the easier it is to tell him 'that's not exactly "
            "right' (jre-s102, lex-s100).",
            "Under-specifies strategy 'on purpose' so employees can improve on it (lex-s112); passes on what he learns "
            "at once (lex-s126).",
        ],
        "against": [
            "'Oftentimes, I've already made up my mind' and uses new information 'to shape everybody else's belief "
            "system' until '100% buy-in' (lex-s016, lex-s017).",
            "Admitted a sexual affair with a senior NVIDIA employee, a code-of-conduct violation (senate-s083, "
            "senate-s086); does not know whether she has taken leave (senate-s085).",
            "His spokesman told the press his dealings with Alice Huang were not unusual; 'I did not share that I had "
            "sex with Alice' (senate-s039).",
            "Would treat the same conduct by a subordinate as 'an extreme violation of conduct' to be investigated, "
            "without saying it would cost them the job (senate-s111).",
            "Calls out staff who could have contributed to a problem and did not (lex-s006).",
        ],
        "evidence": ["lex-s005", "lex-s119", "lex-s015", "jre-s102", "lex-s016", "lex-s017", "senate-s083",
                     "senate-s039", "senate-s111"],
    },
]

# ------------------------------------------------------------------ policy beliefs
P["policy_beliefs"] = [
    {
        "area": "China chip sales",
        "belief": "American chip makers should compete for the Chinese market instead of conceding it: America gets the "
                  "newest chips first and in the greatest quantity, and older generations are sold around the world, "
                  "China included.",
        "held": "shifted",
        "consistency": "The outline is the same in April 2026 and under oath, but the April version had no stated limit "
                       "('any marginal sales' are beneficial; 'So what?' to sending China compute), while the sworn "
                       "version is confined to previous-generation chips and made conditional on government policy.",
        "interest": "aligned",
        "evidence": ["dwarkesh-s104", "dwarkesh-s110", "dwarkesh-s119", "dwarkesh-s129", "dwarkesh-s130", "senate-s132",
                     "senate-s133", "senate-s139", "senate-s166", "senate-s180"],
    },
    {
        "area": "Export controls",
        "belief": "Chip export controls on China have backfired by speeding up China's own chip industry, and the rules "
                  "should be rebalanced so that NVIDIA can win business around the world.",
        "held": "shifted",
        "consistency": "Argued forcefully to Patel ('a policy mistake' that has 'turned out badly for the United "
                       "States'); under oath it shrank to 'different views', a claim that NVIDIA only explains "
                       "unintended consequences, and praise for the new rule as 'a step in the right direction', "
                       "without the earlier criticism being withdrawn.",
        "interest": "aligned",
        "evidence": ["dwarkesh-s094", "dwarkesh-s099", "dwarkesh-s121", "dwarkesh-s128", "dwarkesh-s133", "dwarkesh-s134",
                     "senate-s095", "senate-s127", "senate-s190"],
    },
    {
        "area": "Remote access to chips abroad",
        "belief": "Letting Chinese companies rent NVIDIA computing power located outside China was a deliberate feature "
                  "of the earlier export rules, not a loophole, and changing it has costs as well as benefits.",
        "held": "first stated under oath",
        "consistency": "Raised only in the hearing, where he also conceded 'largely no difference' in capability "
                       "between remote access and possession, said the old policy 'had wisdom in it', and called the "
                       "new rule that restricts it a step in the right direction.",
        "interest": "aligned",
        "evidence": ["senate-s137", "senate-s138", "senate-s127", "senate-q171", "senate-q172"],
    },
    {
        "area": "Smuggling and enforcement",
        "belief": "Diversion is unacceptable but happens downstream of NVIDIA's direct customers, where no chip company "
                  "can know the end user; stopping it takes government and industry together, plus technology that "
                  "tracks where chips are.",
        "held": "first stated under oath",
        "consistency": "Never discussed before the hearing; under oath he said both that he believes computers with "
                       "NVIDIA chips are being smuggled and that he has 'great confidence' NVIDIA chips are not being "
                       "diverted, and both that NVIDIA has no system for knowing end users and that it is aware of its "
                       "customers' customers.",
        "interest": "aligned",
        "evidence": ["senate-s010", "senate-s020", "senate-s036", "senate-s038", "senate-s126", "senate-s192",
                     "senate-s195", "senate-s197"],
    },
    {
        "area": "Government versus company in compliance",
        "belief": "The government sets export policy and NVIDIA's duty is to comply fully and explain unintended "
                  "consequences; what the government now wants, a partner in enforcing national security, goes beyond "
                  "legal compliance.",
        "held": "first stated under oath",
        "consistency": "A hearing position, repeated throughout the testimony with the claim that NVIDIA has complied "
                       "'fully at all times' and with no violation conceded; in April he was arguing against the policy, "
                       "not deferring to it.",
        "interest": "neutral",
        "evidence": ["senate-s007", "senate-s035", "senate-s037", "senate-s057", "senate-s058", "senate-s096",
                     "senate-s116", "senate-s190"],
    },
    {
        "area": "U.S. AI leadership and the American tech stack",
        "belief": "America must win the AI competition, and it wins when the rest of the world builds its AI on American "
                  "technology at every layer, chips included.",
        "held": "firmly",
        "consistency": "Said in all five appearances and unchanged under oath, the most stable position in the record, "
                       "though he conceded to Patel that building on the American stack gives 'no guarantee' against "
                       "hostile use.",
        "interest": "aligned",
        "evidence": ["jre-s014", "jre-s054", "gtc-s040", "lex-s083", "dwarkesh-s072", "dwarkesh-s093", "dwarkesh-s103",
                     "dwarkesh-q044", "senate-s003", "senate-s004", "senate-s181", "senate-s187"],
    },
    {
        "area": "America first and most",
        "belief": "The United States should always have the most advanced chips first, and more of them than any other "
                  "country.",
        "held": "firmly",
        "consistency": "Stated to Patel in April and repeatedly under oath in the same words; his April description of "
                       "allocation as first in, first out has no America-first step, under oath he said 'sell to "
                       "United States American companies first', and when a senator said NVIDIA had lobbied against a "
                       "bill requiring this he said he did not know the bill's details.",
        "interest": "neutral",
        "evidence": ["dwarkesh-s055", "dwarkesh-s074", "dwarkesh-s097", "dwarkesh-s130", "senate-s005", "senate-s165",
                     "senate-s167", "senate-s168", "senate-s186"],
    },
    {
        "area": "China as adversary",
        "belief": "China's government is an adversary and a security threat, but treating China as an enemy is not the "
                  "safest course; American and Chinese AI researchers should be talking.",
        "held": "shifted",
        "consistency": "To Fridman in March China drew only admiration; to Patel in April 'adversary' came with an "
                       "immediate qualification and a call for dialogue; under oath he gave an unqualified yes that "
                       "China's government threatens U.S. security and did not mention dialogue.",
        "interest": "aligned",
        "evidence": ["lex-s054", "lex-s056", "dwarkesh-s066", "dwarkesh-s067", "dwarkesh-s068", "dwarkesh-s101",
                     "senate-s094", "senate-s131", "senate-s178"],
    },
    {
        "area": "China's capability",
        "belief": "China already has the compute, chip capacity, energy and researchers it needs, so withholding NVIDIA "
                  "chips does not hold it back.",
        "held": "shifted",
        "consistency": "Grew from general admiration (Fridman) into specific claims used against export controls "
                       "(Patel), where it sits beside his own statements that Chinese researchers are 'limited in "
                       "compute' and that the U.S. has a hundred times more; it was not repeated under oath, where the "
                       "older chips he had called 'plenty good' became 'far inferior'.",
        "interest": "aligned",
        "evidence": ["lex-s049", "lex-s054", "dwarkesh-s063", "dwarkesh-s075", "dwarkesh-s078", "dwarkesh-s081",
                     "dwarkesh-s086", "dwarkesh-s096", "dwarkesh-s113", "senate-s008", "senate-s071", "senate-s180"],
    },
    {
        "area": "AI risk and regulation",
        "belief": "AI risk is an engineering and security problem that history and industry cooperation will manage; "
                  "loss of human control is extremely unlikely, and frightening people about AI does harm.",
        "held": "firmly",
        "consistency": "The same view from Rogan in December 2025 to the Senate a year later; only the safeguard he "
                       "names changes with the room (industry cooperation, limits on agents, agents watching agents, "
                       "open models), and none of his catalogued statements calls for regulation of AI developers.",
        "interest": "aligned",
        "evidence": ["jre-s016", "jre-s026", "jre-s030", "jre-s034", "gtc-s073", "lex-s028", "dwarkesh-s070",
                     "dwarkesh-s126", "senate-s106"],
    },
    {
        "area": "Open models",
        "belief": "Open models are necessary for AI to reach every industry and country and for AI safety, and NVIDIA "
                  "will keep building and funding them; frontier models sold as products can stay proprietary.",
        "held": "firmly",
        "consistency": "Backed in the keynote, with Fridman, with Patel and under oath; the stated reason moved from "
                       "spreading AI, with China credited as the largest open-source contributor, to 'America's freedom "
                       "to innovate', and the spending he cites moved from billions invested in infrastructure to 'tens "
                       "of billions of dollars' on NVIDIA's own models.",
        "interest": "aligned",
        "evidence": ["gtc-s039", "gtc-s076", "gtc-s078", "lex-s053", "lex-s057", "lex-s058", "dwarkesh-s071",
                     "dwarkesh-s125", "senate-s006", "senate-s105", "senate-s106"],
    },
    {
        "area": "Distillation",
        "belief": "Distillation is studying a competitor's product and learning from it, and almost every model company "
                  "does some form of it.",
        "held": "first stated under oath",
        "consistency": "Addressed only in the hearing, where he kept the description after being told of a reported "
                       "case involving 24,000 fraudulent accounts, said he was not familiar with it, and added that "
                       "such activity is 'obviously' possible to stop.",
        "interest": "aligned",
        "evidence": ["senate-s118", "senate-s119", "senate-s120", "senate-q143"],
    },
    {
        "area": "Jobs",
        "belief": "AI automates tasks, not the purpose of a job, so professions such as radiology and software "
                  "engineering will grow; a worker whose job is only a task will be replaced, and warnings of mass job "
                  "loss do harm.",
        "held": "firmly",
        "consistency": "The same argument and the same radiologist example in three interviews, with the same concession "
                       "each time he was pressed; his word for those who warn of job loss hardened from 'alarmist' in "
                       "March to 'doomers' in April, and the subject did not arise under oath.",
        "interest": "aligned",
        "evidence": ["jre-s041", "jre-s042", "jre-s045", "jre-s047", "gtc-s083", "lex-s109", "lex-s110", "lex-s115",
                     "dwarkesh-s010", "dwarkesh-s011", "dwarkesh-s127"],
    },
    {
        "area": "Energy",
        "belief": "Energy is the binding constraint on AI and on re-industrialisation, and policy should expand supply: "
                  "pro-growth energy policy, small nuclear reactors, and use of the grid's idle capacity.",
        "held": "firmly",
        "consistency": "Energy is the limit in every appearance while the remedy varies with the audience (Trump's "
                       "energy policy, small reactors, tokens per watt, idle grid capacity); he also told Rogan that "
                       "AI's energy needs will be 'minuscule' for most people within ten years.",
        "interest": "aligned",
        "evidence": ["jre-s009", "jre-s010", "jre-s057", "jre-s059", "gtc-s045", "lex-s029", "lex-s040", "lex-s080",
                     "dwarkesh-s015", "senate-s191"],
    },
    {
        "area": "Onshoring and industrial policy",
        "belief": "The United States should re-industrialise and bring chip, computer and AI-factory manufacturing home, "
                  "and NVIDIA's growth is helping to do that.",
        "held": "firmly",
        "consistency": "Said to Rogan, Fridman, Patel and the Senate in the same terms; none of his catalogued "
                       "statements addresses the security of supply from Taiwan, where TSMC appears only as a supplier "
                       "he trusts without a contract, and under oath he confirmed a non-public agreement connected to "
                       "the Mellanox acquisition, saying NVIDIA wanted to keep Mellanox's engineers in Israel.",
        "interest": "aligned",
        "evidence": ["jre-s006", "jre-s010", "jre-s011", "lex-s062", "lex-s085", "dwarkesh-s016", "dwarkesh-s059",
                     "senate-s163", "senate-s187"],
    },
    {
        "area": "Defence and military AI",
        "belief": "It is good that the U.S. military uses AI and that technologists work on defence; military strength "
                  "deters war, and the United States is in an arms race with China that it must win.",
        "held": "firmly",
        "consistency": "Consistent from Rogan to the Senate; under oath he agreed that NVIDIA's general-purpose chips "
                       "can strengthen a military and its intelligence services and, asked whether selling them to "
                       "China helps or harms the U.S. in that race, answered that sales generate tax revenue for the "
                       "U.S. military.",
        "interest": "neutral",
        "evidence": ["jre-s020", "jre-s021", "jre-s022", "lex-s084", "senate-s131", "senate-s178", "senate-s179",
                     "senate-s180"],
    },
]

# ------------------------------------------------------------------ philosophies
P["philosophies"] = [
    {
        "title": "Suffering is part of the journey",
        "text": "He holds that anything built from nothing demands long stretches of suffering, loneliness, fear and "
                "humiliation, and that successful people mislead when they make the work look like joy. He applies it "
                "to himself as a rule of endurance: expect the setbacks, be hard on yourself, forget them and go on.",
        "in_his_words": "jre-s130",
        "evidence": ["jre-s130", "jre-s129", "jre-s114", "lex-s095", "lex-s092", "lex-s090"],
    },
    {
        "title": "Thirty days from going out of business",
        "text": "He says fear of failure drives him more than any wish to succeed, and that the insecurity of NVIDIA's "
                "first years has never left him. He treats that anxiety as a working tool: it is why he works every "
                "waking hour and keeps asking whether yesterday's judgment is still right.",
        "in_his_words": "jre-s094",
        "evidence": ["jre-s094", "jre-s092", "jre-s093", "jre-s095", "jre-s097", "jre-s104", "lex-s114"],
    },
    {
        "title": "Believe in a future, then hold the bet",
        "text": "Once his reasoning convinces him an outcome will happen, he commits the company to it and stays through "
                "years of cost and doubt, re-checking the assumptions as he goes. CUDA is his example: it consumed most "
                "of NVIDIA's profits and cut the company's value to a fraction before it paid off. The horizon has no "
                "end date: he says he does not believe in succession planning and hopes to die on the job.",
        "in_his_words": "lex-s014",
        "evidence": ["lex-s014", "jre-s125", "lex-s008", "gtc-s005", "dwarkesh-s043", "lex-s096", "lex-s124",
                     "lex-s127"],
    },
    {
        "title": "The platform is the installed base; never concede a market",
        "text": "He competes by building a platform others must build on, and counts its installed base, not any one "
                "chip, as NVIDIA's most important property. From that follows his rule on markets: a share lost in "
                "competition is acceptable, a share conceded is not, because ecosystems are sticky and a conceded "
                "market is not won back. He applies the same logic to China.",
        "in_his_words": "lex-s010",
        "evidence": ["lex-s010", "lex-s065", "jre-s079", "gtc-s003", "dwarkesh-s021", "dwarkesh-s108", "dwarkesh-s129",
                     "senate-s139"],
    },
    {
        "title": "As much as needed, as little as possible",
        "text": "NVIDIA should do only the work that would not get done without it and leave the rest to partners. He "
                "uses the rule to explain why NVIDIA builds neither computers for end customers nor clouds, and why it "
                "invests in customers only when they need it. It also means, as he told the Senate, that NVIDIA sells "
                "to computer makers and that the companies that finally use its chips are its customers' customers.",
        "in_his_words": "dwarkesh-s042",
        "evidence": ["dwarkesh-s042", "dwarkesh-s002", "dwarkesh-s044", "dwarkesh-s046", "dwarkesh-s052", "lex-s019",
                     "lex-s048", "senate-s035"],
    },
    {
        "title": "The company is a machine for its product",
        "text": "He rejects standard organisation charts: about 60 experts report to him, there are no one-on-one "
                "meetings, and problems are worked in front of the whole group from first principles against the limit "
                "of what physics allows. He reasons aloud all day so that people can interrupt, and says he has often "
                "decided already and is shaping what they believe. Under oath he defended this structure as the reason "
                "for NVIDIA's breakthroughs.",
        "in_his_words": "lex-s002",
        "evidence": ["lex-s002", "lex-s003", "lex-s005", "lex-s016", "lex-s045", "lex-s046", "lex-s100", "lex-s126",
                     "jre-s077", "senate-s102"],
    },
    {
        "title": "Trust instead of contracts",
        "text": "He prizes trust above written terms: three decades of business with TSMC without a contract, suppliers "
                "who invest billions after he explains his outlook, a price that stands once quoted. He starts from the "
                "assumption that people want to do good and says this sometimes gets him taken advantage of.",
        "in_his_words": "lex-s061",
        "evidence": ["lex-s061", "lex-s062", "dwarkesh-s059", "lex-s037", "lex-s038", "dwarkesh-s058", "lex-s128"],
    },
    {
        "title": "Technology spreads, and history is the guide",
        "text": "He believes each new technology diffuses into everything, makes people more capable and is made safe by "
                "the same effort that built it, as cars and cybersecurity were. He uses that precedent to answer fears "
                "about AI and jobs: tools replace tasks, not purposes, and abundance follows. Character, he says, will "
                "matter more once intelligence is a commodity.",
        "in_his_words": "jre-s016",
        "evidence": ["jre-s016", "jre-s018", "jre-s023", "jre-s047", "jre-s049", "jre-s013", "lex-s118", "lex-s120",
                     "gtc-s083"],
    },
    {
        "title": "Luck, benefactors and the American dream",
        "text": "He tells his own story as that of an immigrant child whose parents gave up everything, who cleaned "
                "toilets and washed dishes, and whose company was saved more than once by other people's generosity and "
                "by luck. From it he draws gratitude to the United States and the belief that success does not require "
                "elite credentials.",
        "in_his_words": "jre-s118",
        "evidence": ["jre-s118", "jre-s115", "jre-s116", "jre-s117", "jre-s119", "jre-s121", "jre-s061", "jre-s073",
                     "jre-s122", "senate-s001"],
    },
]

# ------------------------------------------------------------------ drives
P["drives"] = [
    {
        "title": "Survival and the fear of failing",
        "text": "He returns unprompted to how close NVIDIA came to dying and to the anxiety that has stayed with him "
                "since: '30 days from going out of business' for 33 years, low points 'all the time', constant "
                "re-checking of whether he is still right. Under oath the same history is offered as explanation: his "
                "habits were formed when NVIDIA made video-game chips and did not change as it grew.",
        "evidence": ["jre-s092", "jre-s093", "jre-s094", "jre-s097", "jre-s104", "lex-s090", "lex-s114", "senate-q100"],
    },
    {
        "title": "Work and suffering as identity",
        "text": "He describes work as something inherited ('the work gene, the suffering gene'), says both his children "
                "work at NVIDIA every day, and measures himself by endurance. The humble jobs of his youth, cleaning "
                "toilets and washing dishes, are cited in three of the five recordings.",
        "evidence": ["jre-s114", "jre-s113", "jre-s116", "jre-s130", "lex-s101", "lex-s087", "senate-s001"],
    },
    {
        "title": "Being the foundation everyone builds on",
        "text": "The installed base, the ecosystem and the 'American tech stack' are one idea at three scales: other "
                "people's work should run on his platform. It organises his account of NVIDIA's moat, of why NVIDIA "
                "funds customers and open models, and of what the United States should want from the world.",
        "evidence": ["jre-s079", "gtc-s003", "gtc-s016", "lex-s065", "dwarkesh-s021", "dwarkesh-s062", "dwarkesh-s072",
                     "senate-s004"],
    },
    {
        "title": "America, gratitude and belonging",
        "text": "He speaks of the United States with an immigrant's gratitude and insists that NVIDIA be counted as part "
                "of it: 'Do you consider me part of the United States?' He raised President Trump unprompted with "
                "Rogan, and he began his sworn statement with his arrival at nine and his first jobs.",
        "evidence": ["jre-s118", "jre-s119", "jre-s100", "dwarkesh-s098", "lex-s083", "senate-s001", "senate-s002"],
    },
    {
        "title": "The inevitability of compute",
        "text": "He treats demand for computing as a law more than a forecast: intelligence scales with compute, every "
                "data centre becomes a token factory, and the hyperscalers' spending 'will be consumed' however large. "
                "He attaches certainty words to these claims ('inevitable', 'absolutely certain') and in these "
                "recordings describes no scenario in which they fail.",
        "evidence": ["lex-s022", "gtc-s036", "gtc-s042", "gtc-s046", "gtc-s051", "lex-s073", "lex-s078", "lex-s079"],
    },
    {
        "title": "Being doubted, then proved right",
        "text": "He favours the story in which nobody believed him and events proved him right: no one wanted the first "
                "DGX-1 or CUDA, inference was called easy, an analyst wrote that he had 'sandbagged' an efficiency "
                "claim. With Patel he projected the story forward, predicting that today's export policy will be seen "
                "within a few years to have conceded the Chinese market 'for no good reason at all'.",
        "evidence": ["jre-s064", "jre-s126", "gtc-s044", "gtc-s047", "dwarkesh-s020", "lex-s021", "dwarkesh-s128"],
    },
]

# ------------------------------------------------------------------ patterns
P["patterns"] = [
    {
        "title": "Answers the neighbouring question",
        "text": "Faced with a question he does not want, he answers one beside it. Loss of control of AI became my AI "
                "against yours; whether a relationship with a major buyer was normal became who managed the account; "
                "the security cost of selling to China became the commercial cost of not selling; whether China sales "
                "help or harm in a military race became tax revenue. When pressed he concedes in a few words ('It "
                "could, yeah') and returns to his point.",
        "evidence": ["jre-s031", "jre-q025", "jre-q028", "senate-s076", "senate-q082", "dwarkesh-s123", "dwarkesh-q064",
                     "senate-s179"],
    },
    {
        "title": "Argues by definition",
        "text": "Many of his arguments turn on redefining a word. Safety is doing what the user expects; a job is a "
                "purpose, not a task; the test for AGI did not say the company had to last ('you didn't say forever'); "
                "an agreement was 'non-public', not secret; Megaspeed was 'a customer of a customer'; remote access was "
                "'a feature of the last policy', not a loophole; distillation is 'Studying a competitor's product'.",
        "evidence": ["jre-s019", "jre-s042", "lex-s105", "senate-s163", "senate-s122", "senate-s137", "senate-s120",
                     "senate-s109"],
    },
    {
        "title": "One analogy, one example",
        "text": "He argues from precedent and household comparison more than from data: history is a guide, AI is like "
                "cars or cybersecurity, a Cuisinart replaces the vegetable chopper. A single case, radiologists, "
                "carries his jobs argument in three interviews, with the failed prediction dated about five years ago "
                "in one and ten in another. When Patel offered technical counter-examples he replied with short "
                "assertions such as 'I'm telling you what it is'.",
        "evidence": ["jre-s016", "jre-s018", "jre-s047", "jre-s041", "jre-s040", "lex-s108", "dwarkesh-s012",
                     "dwarkesh-s111", "dwarkesh-s084"],
    },
    {
        "title": "Absolutes and his own authority",
        "text": "In commercial rooms he speaks in superlatives and offers his own word as the evidence: 'bar none', "
                "'It's 100% Anthropic', 'Fact.', 'There's no question in my mind'. The keynote is the extreme case: "
                "about 70% promotion by the reviewers' estimate, the fewest hedges of any recording (2.2 per 1,000 "
                "words), and 84 of 90 statements serving NVIDIA's interest. Under oath his absolutes halve.",
        "evidence": ["dwarkesh-s024", "dwarkesh-s029", "dwarkesh-s125", "gtc-s037", "gtc-s048", "gtc-s010", "gtc-s047"],
    },
    {
        "title": "The same fact pointed two ways",
        "text": "He uses a fact to support one conclusion and its opposite to support another. China's compute is "
                "'enormous' when controls are futile, and the U.S. has 'a hundred times more' when its lead is safe; "
                "China can make the chips itself, and buys NVIDIA's because they are better; supply is short "
                "everywhere, and available 'in abundance' in the United States; older chips are 'plenty good' in April "
                "and 'far inferior' under oath; old GPUs keep their value, and customers should move to the newest as "
                "soon as they can.",
        "evidence": ["dwarkesh-s075", "dwarkesh-s096", "dwarkesh-s113", "dwarkesh-s114", "dwarkesh-s007", "dwarkesh-s102",
                     "dwarkesh-s081", "senate-s180", "gtc-s004", "gtc-s057"],
    },
    {
        "title": "NVIDIA's interest stated as America's",
        "text": "He does not argue that NVIDIA's sales and the national interest happen to coincide; he treats them as "
                "one thing. He asks to be counted as 'part of the United States', says NVIDIA's taxes fund the military, and "
                "names its chip layer as one of five the country must win. Those who disagree are described as serving 'one company', as 'the "
                "doomers', or as holding a 'loser premise'.",
        "evidence": ["dwarkesh-s098", "dwarkesh-s100", "dwarkesh-s103", "dwarkesh-s117", "lex-s083", "senate-s179",
                     "senate-s187", "dwarkesh-s107", "dwarkesh-s010"],
    },
]

# ------------------------------------------------------------------ pressure
P["pressure"] = [
    {
        "title": "Two kinds of pressure, two styles",
        "text": "Challenged without an oath, by Dwarkesh Patel, he fought: 14 deflections and no 'don't recall' in 71 "
                "exchanges, counter-questions, demands that Patel 'acknowledge' his points, and labels for the argument "
                "such as 'narrow-minded' and 'loser premise'. Challenged under oath he did the reverse: 'sir' and "
                "'ma'am', short answers, no labels for his questioners' arguments beyond a few sharp corrections, and "
                "26 answers that he did not recall or know. "
                "His share of direct answers was almost the same in both (39% and 42%), against 74% and 79% in the two "
                "friendly interviews.",
        "evidence": ["dwarkesh-s109", "dwarkesh-s110", "dwarkesh-s122", "dwarkesh-s107", "dwarkesh-q055", "senate-s051",
                     "senate-s151", "senate-q193"],
    },
    {
        "title": "Non-recall concentrates on what he knew and when",
        "text": "His non-recall is not spread evenly. He could not say when he learned of the stop-ship, whether or "
                "when Commerce was told, whether anyone vetted Alice Huang, whether NVIDIA settled with the SEC in "
                "2022, or whether he made a remark a senator quoted to him; 27 of his 37 recorded non-answers are of "
                "this kind. He recalled exactly the number of calls from the President and Vice President, when he met "
                "Alice Huang, and how many times he has met each senior Chinese figure. Told his memory seemed "
                "convenient, he said NVIDIA is a very large company with many things going on.",
        "evidence": ["senate-s046", "senate-s051", "senate-s055", "senate-s161", "senate-s173", "senate-s168",
                     "senate-s061", "senate-s141", "senate-s169", "senate-s151"],
    },
    {
        "title": "Beliefs instead of facts, and no yes or no",
        "text": "The central denials are worded as belief: 'It is my belief', 'I do not believe', 'I do believe we "
                "knew'. Asked to affirm an earlier public claim under oath, he said his statement was truthful 'In the "
                "context of your question'. Asked what he himself thinks about selling to China, Department of War "
                "review of exports or the Uyghurs, he returned each to the government; his own view on China sales "
                "came out on the second or third request, in a fixed formula.",
        "evidence": ["senate-s011", "senate-s025", "senate-s029", "senate-s132", "senate-s133", "senate-s171",
                     "senate-q164", "senate-q268"],
    },
    {
        "title": "Answers that moved while he was being questioned",
        "text": "Several sworn answers changed within minutes under follow-up. 'No, sir' became 'Not that I recall'; "
                "'I don't believe so' was followed by 'We have questions from the DOJ'; 'investigations that we are "
                "part of' became 'No, NVIDIA is conducting'; advice that he did not have to disclose a relationship "
                "became advice that the forms were filled out properly, given after the press story; 'I would clearly "
                "say yes' to a commitment became 'I'm delighted to consider it'. Most of the changes added a hedge; "
                "two added a disclosure.",
        "evidence": ["senate-s140", "senate-s142", "senate-q278", "senate-s204", "senate-s209", "senate-s210",
                     "senate-s100", "senate-s143", "senate-s145", "senate-s191", "senate-q259"],
    },
    {
        "title": "Directness follows the subject, not the tone",
        "text": "In the hearing he was most direct about the Trump administration (21 of 29 answers) and about personal "
                "chronology, and least direct about smuggling and Megaspeed (18 of 59) and about what he knew. "
                "Hostility did not predict it: Sen. Warner's adversarial questions about the President drew direct "
                "answers 78% of the time, while Sen. Hagerty's calmer questions on governance drew one direct answer "
                "in five. He pushed back fast on particular points: no million-dollar dinner, no deal, 'your "
                "misunderstanding' on Singapore, 'We were not in love'.",
        "evidence": ["senate-s061", "senate-s066", "senate-s068", "senate-s072", "senate-s107", "senate-s175",
                     "senate-s183", "senate-q118", "senate-q120"],
    },
]

# ------------------------------------------------------------------ lenses
P["lenses"] = {
    "policymakers": {
        "audience": "World leaders and policymakers",
        "summary": "His goals for American AI leadership are stable enough to plan around; his positions on China "
                   "sales, export controls and enforcement track NVIDIA's revenue and were narrowed, not abandoned, "
                   "under oath.",
        "points": [
            {"text": "Stable in every recording, sworn and unsworn: America must lead, the world should build on "
                     "American technology, and America should get the newest chips first and most. These can be taken "
                     "as his settled position.",
             "evidence": ["dwarkesh-s072", "senate-s004", "dwarkesh-s130", "senate-s005", "jre-s054"]},
            {"text": "Tracks commercial interest: every policy he advocates would raise NVIDIA's sales or lower its "
                     "obligations, and he presents NVIDIA's interest as the national interest. Weigh his policy advice "
                     "as that of an interested party: 410 of 704 statements align with NVIDIA's commercial interest.",
             "evidence": ["dwarkesh-s098", "dwarkesh-s117", "dwarkesh-s123", "senate-s179", "senate-s187"]},
            {"text": "Changed under oath: on China he went from 'any marginal sales' and 'So what?' in April to "
                     "previous-generation chips only, if the government allows. The April interview shows what he "
                     "argues when not under oath; its criticism of export controls was not withdrawn in the hearing, "
                     "only left unsaid.",
             "evidence": ["dwarkesh-s110", "dwarkesh-s119", "dwarkesh-s134", "senate-s132", "senate-s133", "senate-s095"]},
            {"text": "Sworn concessions usable in rule-making: computers with NVIDIA chips are being smuggled; remote "
                     "access makes 'largely no difference' in capability from possession; NVIDIA has no system for "
                     "knowing end users; the new rule needs chip-location monitoring to work.",
             "evidence": ["senate-s020", "senate-s137", "senate-s195", "senate-s126", "senate-s127", "senate-s036"]},
            {"text": "He will not give a personal view under oath on contested questions and defers to 'whatever "
                     "policy' the government sets. Expect compliance language in formal settings and advocacy "
                     "elsewhere, including, by his own account, to U.S. leaders and to China's Vice Premier.",
             "evidence": ["senate-s132", "senate-s190", "senate-s171", "senate-s095", "senate-s169", "jre-s008"]},
            {"text": "Commitments made under oath that can be followed up: an accounting of Southeast Asian sales, the "
                     "date Commerce was told about Megaspeed, the findings on Megaspeed's affiliates, and a report on "
                     "how NVIDIA chips came to be used in a case a senator raised. He gave no firm commitment to hand "
                     "over his old devices.",
             "evidence": ["senate-s021", "senate-s056", "senate-s136", "senate-s164", "senate-s158", "senate-s113"]},
        ],
    },
    "investors": {
        "audience": "Investors",
        "summary": "By his own description NVIDIA is organised around him: 60 direct reports, no named successor, and "
                   "a board he did not tell about the conduct that led to his resignation; his demand and moat claims "
                   "are consistent, unhedged and largest in friendly rooms.",
        "points": [
            {"text": "Key-person risk, stated by him: about 60 direct reports and no one-on-ones; 'I don't believe in "
                     "succession planning'; he hopes to die on the job. Under oath he said the board 'is serious about "
                     "succession planning' but names no heir, and he defended the structure when asked to change it.",
             "evidence": ["lex-s003", "lex-s124", "lex-s127", "senate-s103", "senate-s104", "senate-s102"]},
            {"text": "Disclosure to the board: he did not volunteer his affairs, the board 'did not ask me directly "
                     "until recently', and a company spokesman spoke publicly without the facts. Earlier he described "
                     "having 'many friends' on the board and said he shapes the board's beliefs every day.",
             "evidence": ["senate-s152", "senate-s153", "senate-s039", "jre-s122", "lex-s016"]},
            {"text": "Legal and regulatory exposure, in his words: NVIDIA has questions from the Justice Department and "
                     "conversations with the SEC; he conceded no export-control violation; he did not recall a 2022 SEC "
                     "settlement. His answers on whether NVIDIA is 'part of' an investigation changed within one "
                     "exchange.",
             "evidence": ["senate-s204", "senate-s206", "senate-s174", "senate-s057", "senate-s173", "senate-s209",
                          "senate-s210"]},
            {"text": "What the chief executive sees: he told Rogan he reads several thousand emails a day and Fridman "
                     "that no conversation with his staff is ever with one person; under oath he said his general "
                     "counsel stopped shipments to Megaspeed and 'I learned about that later', could not say when, and "
                     "explained gaps in recall by NVIDIA's size. Reviewers rated these mild tensions: the earlier "
                     "remarks were about technology and engineering, not compliance.",
             "evidence": ["jre-s111", "lex-s005", "senate-s050", "senate-s051", "senate-s055", "senate-s151"]},
            {"text": "Demand claims point one way and are not hedged: $500 billion through 2026 became 'at least $1 "
                     "trillion' through 2027, and $3 trillion of revenue is possible, 'of course yes'. He states the "
                     "concentration himself (five hyperscalers are 60% of the business) and that NVIDIA funds some of "
                     "its customers, including an investment in OpenAI on the scale of $30 billion.",
             "evidence": ["gtc-s035", "gtc-s036", "lex-s079", "gtc-s041", "dwarkesh-s027", "dwarkesh-s045",
                          "dwarkesh-s051"]},
            {"text": "China and the moat: he puts NVIDIA's China share at 95% four years ago and 'practically zero' "
                     "today, and says no chip is now built only for China, so the H20 write-off will not recur. The "
                     "moat (CUDA's installed base) is the same in every recording; his claim that old GPUs hold their "
                     "value sits beside his advice to move to each new generation as soon as possible.",
             "evidence": ["dwarkesh-s116", "senate-s182", "senate-s043", "senate-s044", "lex-s065", "gtc-s004",
                          "gtc-s057"]},
        ],
    },
    "partners": {
        "audience": "Companies deciding whether to work with NVIDIA",
        "summary": "He describes a company that deals on trust, fixed prices and long commitments and expects the same "
                   "in return; his sworn testimony shows scrutiny of customers' customers rising and commitments made "
                   "under pressure being qualified.",
        "points": [
            {"text": "Price and supply: he says NVIDIA does not sell to the highest bidder or raise a quoted price when "
                     "demand surges, and allocates first in, first out to those with purchase orders. He also says U.S. "
                     "AI labs get the first chance to buy; under oath, rejecting the idea that NVIDIA creates scarcity "
                     "at home, he said 'sell to United States American companies first'.",
             "evidence": ["dwarkesh-s057", "dwarkesh-s058", "dwarkesh-s054", "dwarkesh-s055", "dwarkesh-s097",
                          "senate-s186"]},
            {"text": "Compliance is tightening downstream: NVIDIA requires computer makers to comply with export "
                     "controls, is 'increasingly' vetting its customers' customers, verifies chip location with Fleet "
                     "Intelligence, reconciles inventory on site visits, and stopped shipping to a customer that would "
                     "not open boxes for inspection. He also says it has no system for knowing a cloud's end users.",
             "evidence": ["senate-s035", "senate-s122", "senate-s036", "senate-s079", "senate-s050", "senate-s195"]},
            {"text": "Commitments: the product cadence is promised without qualification (a new architecture every "
                     "year) and he says developers can trust '100%' that CUDA will be kept. A commitment requested "
                     "under oath went from 'I would clearly say yes' to 'I'm delighted to consider it' in four "
                     "answers.",
             "evidence": ["dwarkesh-s060", "gtc-s064", "lex-s068", "senate-s191", "senate-q259"]},
            {"text": "He works on trust and expects partners to invest ahead of contracts: no legal contract with TSMC "
                     "in three decades, suppliers asked for billions on his explanation of demand, 'rough justice' when "
                     "forecasts miss. He also tells, with approval, how he once told TSMC he had 'a lot of customers' "
                     "when he had one.",
             "evidence": ["lex-s062", "dwarkesh-s059", "lex-s037", "dwarkesh-s004", "jre-s081", "jre-s086"]},
            {"text": "NVIDIA finances parts of its ecosystem and says so: the neoclouds 'wouldn't exist' without its "
                     "support, it invests in model companies without picking winners, and he calls missing Anthropic "
                     "his mistake. He also says NVIDIA does not want to be in the financing business.",
             "evidence": ["dwarkesh-s045", "dwarkesh-s048", "dwarkesh-s036", "dwarkesh-s050", "dwarkesh-s052"]},
            {"text": "Personal access: he testified that the Megaspeed account was run by his business team 'the "
                     "entire time', and also that its executive phoned him when she was detained and that he then "
                     "called NVIDIA's general counsel. He said NVIDIA was 'delighted' that Megaspeed had Alibaba as a "
                     "customer when it was onboarded.",
             "evidence": ["senate-s076", "senate-s023", "senate-s075", "senate-s125", "senate-s211"]},
        ],
    },
}

_A = PROJECT / "data" / "analysis"
_S = {s["sid"]: s for s in json.loads((_A / "scored_statements.json").read_text())}
_Q = {q["qid"]: q for q in json.loads((_A / "qa_scored.json").read_text())}
_ORD = {"jre": 0, "gtc": 1, "lex": 2, "dwarkesh": 3, "senate": 4}


def _when(i):
    if i in _S:
        return (_ORD[_S[i]["video"]], _S[i]["start"])
    q = _Q[i]
    return (_ORD[q["video"]], q.get("a_start") or q.get("q_start") or 0)


for b in P["policy_beliefs"]:
    b["evidence"] = sorted(b["evidence"], key=_when)

OUT.write_text(json.dumps(P, indent=1, ensure_ascii=False) + "\n")
print("wrote", OUT, OUT.stat().st_size, "bytes")

#!/usr/bin/env python3
"""Build speakers.manual.json for the 2026-12-03 Senate Banking hearing and validate it."""
import json
import pathlib
import re
import sys

BASE = str(pathlib.Path(__file__).resolve().parent.parent / "data" / "videos" / "2026-12-03_senate_WB6H2CXILKw")
UNITS = f"{BASE}/units.review.txt"
OUT = f"{BASE}/speakers.manual.json"

H = "Jensen Huang"
PRE = "Pre-hearing (no speech)"
OTHER = "Other (staff / off-mic)"
SCOTT = "Sen. Tim Scott"
WARREN = "Sen. Elizabeth Warren"
TILLIS = "Sen. Thom Tillis"
CRAPO = "Sen. Mike Crapo"
REED = "Sen. Jack Reed"
ROUNDS = "Sen. Mike Rounds"
WARNER = "Sen. Mark Warner"
VH = "Sen. Chris Van Hollen"
KENNEDY = "Sen. John Kennedy"
CCM = "Sen. Catherine Cortez Masto"
HAGERTY = "Sen. Bill Hagerty"
WARNOCK = "Sen. Raphael Warnock"
LUMMIS = "Sen. Cynthia Lummis"
KIM = "Sen. Andy Kim"
BRITT = "Sen. Katie Britt"
GALLEGO = "Sen. Ruben Gallego"
RICKETTS = "Sen. Pete Ricketts"
LBR = "Sen. Lisa Blunt Rochester"
BANKS = "Sen. Jim Banks"
ALSO = "Sen. Angela Alsobrooks"
CRAMER = "Sen. Kevin Cramer"
MORENO = "Sen. Bernie Moreno"
MCC = "Sen. Dave McCormick"

CB = "chair business"
Q = "questioning"

# (u0, u1, speaker, kind)
blocks = [
    (0, 7, PRE, "preroll"),
    (8, 78, SCOTT, "opening statement"),
    (79, 127, WARREN, "opening statement"),
    (128, 135, SCOTT, CB),
    (136, 214, SCOTT, "witness statement"),
    (215, 215, TILLIS, CB),
    (216, 216, SCOTT, CB),
    (217, 217, TILLIS, CB),
    (218, 218, SCOTT, CB),
    (219, 223, TILLIS, CB),
    (224, 228, SCOTT, CB),
    (229, 234, TILLIS, CB),
    (235, 243, SCOTT, CB),
    (244, 308, SCOTT, Q),
    (309, 391, WARREN, Q),
    (392, 392, SCOTT, CB),
    (393, 466, CRAPO, Q),
    (467, 467, SCOTT, CB),
    (468, 553, REED, Q),
    (554, 554, SCOTT, CB),
    (555, 629, ROUNDS, Q),
    (630, 630, SCOTT, CB),
    (631, 715, WARNER, Q),
    (716, 717, SCOTT, CB),
    (718, 793, TILLIS, Q),
    (794, 795, SCOTT, CB),
    (796, 879, VH, Q),
    (880, 880, SCOTT, CB),
    (881, 987, KENNEDY, Q),
    (988, 988, SCOTT, CB),
    (989, 1064, CCM, Q),
    (1065, 1066, SCOTT, CB),
    (1067, 1154, HAGERTY, Q),
    (1155, 1155, SCOTT, CB),
    (1156, 1242, WARNOCK, Q),
    (1243, 1249, SCOTT, CB),
    (1250, 1325, LUMMIS, Q),
    (1326, 1329, SCOTT, CB),
    (1330, 1391, KIM, Q),
    (1392, 1392, SCOTT, CB),
    (1393, 1484, BRITT, Q),
    (1485, 1486, SCOTT, CB),
    (1487, 1582, GALLEGO, Q),
    (1583, 1584, SCOTT, CB),
    (1585, 1648, RICKETTS, Q),
    (1649, 1656, SCOTT, CB),
    (1657, 1721, LBR, Q),
    (1722, 1723, SCOTT, CB),
    (1724, 1806, BANKS, Q),
    (1807, 1807, ROUNDS, CB),
    (1808, 1878, ALSO, Q),
    (1879, 1879, ROUNDS, CB),
    (1880, 1980, CRAMER, Q),
    (1981, 1981, ROUNDS, CB),
    (1982, 2062, MORENO, Q),
    (2063, 2063, SCOTT, CB),
    (2064, 2178, MCC, Q),
    (2179, 2182, SCOTT, CB),
    (2183, 2258, WARREN, Q),
    (2259, 2259, TILLIS, CB),
    (2260, 2260, SCOTT, CB),
    (2261, 2276, TILLIS, CB),
    (2277, 2277, SCOTT, CB),
    (2278, 2288, MORENO, CB),
    (2289, 2290, TILLIS, CB),
    (2291, 2291, SCOTT, CB),
    (2292, 2292, MORENO, CB),
    (2293, 2302, TILLIS, CB),
    (2303, 2305, MORENO, CB),
    (2306, 2306, TILLIS, CB),
    (2307, 2309, SCOTT, CB),
    (2310, 2312, TILLIS, CB),
    (2313, 2319, SCOTT, CB),
    (2320, 2325, SCOTT, "closing"),
    (2326, 2327, OTHER, "closing"),
]

ov = {}


def O(speaker, *units):
    for u in units:
        assert u not in ov, f"duplicate override {u}"
        ov[u] = speaker


# --- witness statement (voice label o but Huang reading) ---
O(H, 136, 146, 157, 167)
# --- Scott Q&A ---
O(H, 298)
# --- Crapo ---
O(H, 455)
# --- Reed ---
O(REED, 480, 492)
O(H, 504)
O(SCOTT, 548)
# --- Rounds ---
O(SCOTT, 559, 626)
O(H, 566, 590, 628)
# --- Warner ---
O(H, 646, 649, 659, 670, 691, 699, 700, 703)
# --- Tillis ---
O(SCOTT, 720, 728, 729, 730, 731, 732, 733)
O(H, 765, 771)
# --- Van Hollen ---
O(H, 841, 878)
O(SCOTT, 877)
# --- Kennedy ---
O(H, 902, 941, 962)
O(SCOTT, 968)
O(KENNEDY, 974)
O(TILLIS, 981, 983)
# --- Cortez Masto ---
O(H, 992)
# --- Hagerty ---
O(H, 1085, 1097, 1118)
O(SCOTT, 1153)
# --- Warnock ---
O(H, 1203)
O(WARNOCK, 1245)
# --- Lummis ---
O(H, 1266, 1322)
# --- Britt ---
O(H, 1398, 1420, 1424, 1443, 1445, 1450, 1479, 1484)
O(SCOTT, 1478, 1480, 1481)
# --- Gallego ---
O(H, 1497, 1518, 1523, 1527, 1556)
O(GALLEGO, 1549)
# --- Ricketts ---
O(H, 1607, 1610)
# --- Blunt Rochester ---
O(LBR, 1672)
O(H, 1684, 1706)
# --- Banks ---
O(H, 1728, 1737, 1739, 1775, 1786)
O(BANKS, 1766)
O(ROUNDS, 1803)
# --- Alsobrooks ---
O(H, 1812, 1816, 1821, 1822, 1823, 1825, 1843, 1872)
# --- Cramer ---
O(H, 1887, 1888, 1892, 1894, 1897, 1930, 1939, 1946)
O(CRAMER, 1908)
# --- Moreno ---
O(H, 2043)
# --- McCormick ---
O(H, 2089, 2102, 2125, 2154, 2165, 2175)
O(MCC, 2167)
# --- Warren follow-up round ---
O(H, 2185, 2199, 2240, 2251)

# (u, marker, first, second)
splits = [
    (226, "thank you, Mr. Chair.", SCOTT, TILLIS),
    (255, "It's extremely complex.", SCOTT, H),
    (379, "I'm asking what's on the form.", H, WARREN),
    (381, "All I'm asking is what you put", H, WARREN),
    (581, "yes sir I'm about to explain that", ROUNDS, H),
    (662, "How many times did the President", H, WARNER),
    (689, "all right let's um i think", H, WARNER),
    (851, "mr wong i understand that", H, VH),
    (896, "yes sir I did", KENNEDY, H),
    (1000, "I'm asking you your position right now.", H, CCM),
    (1004, "and when you've received that security clearance", H, CCM),
    (1007, "There's a briefing that comes after", H, CCM),
    (1040, "my compliance team export control team", CCM, H),
    (1119, "yes", HAGERTY, H),
    (1181, "i have limited i have limited time", H, WARNOCK),
    (1182, "i don't agree with that", H, WARNOCK),
    (1315, "it took me 33 years to build nvidia", LUMMIS, H),
    (1364, "that's precisely one because", KIM, H),
    (1367, "You're saying that there's very likely", H, KIM),
    (1370, "long isn't that exactly what", H, KIM),
    (1385, "and then mr.", H, KIM),
    (1387, "You're not aware that he shared", H, KIM),
    (1415, "so that's it so that's yes", H, BRITT),
    (1460, "Do you think that it should change?", H, BRITT),
    (1534, "so I just want to make clear", H, GALLEGO),
    (1540, "i i just find it astounding", H, GALLEGO),
    (1575, "Okay, sometime later.", H, GALLEGO),
    (1595, "the board the board meeting", RICKETTS, H),
    (1596, "okay mr. chair I suggest", H, RICKETTS),
    (1648, "I'll use it actually.", RICKETTS, SCOTT),
    (1656, "thank you", SCOTT, LBR),
    (1701, "know of any conversation either way", LBR, H),
    (1732, "not not a secret agreement but", H, BANKS),
    (1749, "I disagree sir I I believe", BANKS, H),
    (1757, "you don't know the details of my bill", H, BANKS),
    (1759, "i don't recall making", BANKS, H),
    (1849, "Singapore is a small city state,", ALSO, H),
    (2051, "The way you described it", MORENO, H),
    (2129, "no sir that's not what i", MCC, H),
    (2170, "you as you as the ceo", H, MCC),
    (2182, "and instead of closing comments", SCOTT, WARREN),
    (2192, "Have you been asked to preserve books", H, WARREN),
]

# Units with three or more speaker turns: split exactly with the loader's multi-part form.
# u -> [(speaker, starts_with)]; the first part starts at the beginning of the unit (starts_with None);
# each later starts_with is the first words of that turn (the whole turn when it is under 3 words).
part_splits = {
    197: [(H, None), (SCOTT, "You have about 15 seconds"), (H, "My affairs brought Turmoil to")],
    382: [(WARREN, None), (H, "But we put- What we put-"), (WARREN, "Your credibility is on the line")],
    580: [(H, None), (ROUNDS, "well let me just be clear"), (H, "I'm about to explain")],
    1008: [(H, None), (CCM, "right and in that"), (H, "I did not recall a briefing")],
    1039: [(H, None), (CCM, "let me ask you this"), (H, "we put"), (CCM, "let me ask you this"), (H, "we put mega speed"), (CCM, "you put them")],
    1363: [(KIM, None), (H, "if we learn that they're renting"), (KIM, "how would you learn about that")],
    1384: [(H, None), (KIM, "that mr. Tita reportedly testified"), (H, "the commerce department typically shares")],
    1414: [(BRITT, None), (H, "i believe"), (BRITT, "yes or no"), (H, "i believe that previous generation")],
    1416: [(H, None), (BRITT, "is that yes"), (H, "only if the united states government"), (BRITT, "but but when you speak")],
    1594: [(RICKETTS, None), (H, "no I resigned"), (RICKETTS, "so the board did not ask"), (H, "I resigned"), (RICKETTS, "I'm asking you do the board")],
    1733: [(BANKS, None), (H, "that's the way they describe it"), (BANKS, "your one this morning an article")],
    1748: [(BANKS, None), (H, "I disagree sir"), (BANKS, "you disagree"), (H, "I just made that very"), (BANKS, "we said that you even said")],
    1814: [(ALSO, None), (H, "no ma'am"), (ALSO, "so then i can assume")],
    1886: [(H, None), (CRAMER, "okay from is it important"), (H, "it's very in the United States")],
    2057: [(MORENO, None), (H, "I'm not in a place to"), (MORENO, "yes you are"), (H, "two layers down"), (MORENO, "oh yeah"),
           (H, "how they are really"), (MORENO, "oh yeah absolutely you can"), (H, "I you know what it could"), (MORENO, "well")],
    2127: [(MCC, None), (H, "i don't believe"), (MCC, "i'm not trying to"), (H, "i don't believe so"), (MCC, "but you believe you have a set")],
    2146: [(MCC, None), (H, "in the case of alibaba"), (MCC, "i don't know i might not have")],
    2147: [(MCC, None), (H, "i believe we are aware of our customers"), (MCC, "okay well i don't")],
}

# Notes on the multi-turn units (all now split exactly with part_splits); 'detail' records the reading and any judgment call.
multi = [
    {"u": 197, "resolved_as": "parts", "detail": "Huang reading his statement / Scott 'You have about 15 seconds' / Huang repeats 'My affairs brought Turmoil to the company'."},
    {"u": 382, "resolved_as": "parts", "detail": "Warren 'I'm just going to close by saying-' / Huang 'But we put- What we put-' / Warren 'Your credibility is on the line...'."},
    {"u": 580, "resolved_as": "parts", "detail": "Huang / Rounds 'well let me just be clear ... no sell list' / Huang 'I'm about to explain'."},
    {"u": 1008, "resolved_as": "parts", "detail": "Huang 'I? Recall seeing a video, but I don't recall' / Cortez Masto 'right and in that' / Huang 'I did not recall a briefing.'"},
    {"u": 1039, "resolved_as": "parts", "detail": "Huang '...and we were we put' / Cortez Masto 'let me ask you this' / Huang 'we put' / Cortez Masto 'let me ask you this' / Huang 'we put mega speed' / Cortez Masto 'you put them'. In the next unit (u1040, two-way) the single word 'black' inside Cortez Masto's 'on the block list black on your block list' is left with her."},
    {"u": 1363, "resolved_as": "parts", "detail": "Kim 'power out to' (end of his question) / Huang 'if we learn ... we would surely engage them we would' / Kim 'how would you learn about that ...'."},
    {"u": 1384, "resolved_as": "parts", "detail": "Huang 'was the' / Kim repeats 'that mr. Tita reportedly testified ... at bis' / Huang 'the commerce department typically shares their policy'. Judgment call: the opening 'was the' is read as Huang asking what the question was."},
    {"u": 1414, "resolved_as": "parts", "detail": "Britt '...sold to china or those affiliated with china' / Huang 'i believe' / Britt 'yes or no' / Huang 'i believe that previous generation technologies'. Judgment call: the opening 'have only have a few most advanced first' is kept whole with Britt ('I only have a few [minutes]. Most advanced first, but do you believe...'); 'most advanced first' could be the tail of Huang's previous sentence."},
    {"u": 1416, "resolved_as": "parts", "detail": "Huang 'only if' / Britt 'is that yes' / Huang 'only if the united states government determines to be policy' / Britt 'but but when you speak ...'."},
    {"u": 1594, "resolved_as": "parts", "detail": "Ricketts 'good you said that you resigned did the board ask for your resignation' / Huang 'no I resigned' / Ricketts 'so the board did not ask you for your resignation' / Huang 'I resigned' / Ricketts 'I'm asking you do the board ask'. (Voice label J; the earlier whole-unit override to Ricketts is removed.)"},
    {"u": 1733, "resolved_as": "parts", "detail": "Banks 'agreement with the chinese communist party that's how you assess it' / Huang 'that's the way they describe it i don't think it's' / Banks 'your one this morning an article appeared on cnbc'. Judgment call: 'your one' is read as a misheard 'Mr. Huang' opening Banks's next question."},
    {"u": 1748, "resolved_as": "parts", "detail": "Banks '...is that correct' / Huang 'I disagree sir' / Banks 'you disagree' / Huang 'I just made that very' / Banks 'we said that you even said'."},
    {"u": 1814, "resolved_as": "parts", "detail": "Alsobrooks 'an sec investigation' / Huang 'no ma'am' / Alsobrooks 'so then i can assume ...'."},
    {"u": 1886, "resolved_as": "parts", "detail": "Huang 'amen the whole' (garbled end of his previous sentence) / Cramer 'okay from is it important we win the race ... with China' / Huang 'it's very in the United States It's very important that all of America wins the'."},
    {"u": 2057, "resolved_as": "parts", "detail": "Moreno 'the data centers and no tax' / Huang 'I'm not in a place to tell somebody' / Moreno 'yes you are' / Huang 'two layers down' / Moreno 'oh yeah' / Huang 'how they are really' / Moreno 'oh yeah absolutely you can just not sell to them' / Huang 'I you know what it could do is I could' / Moreno 'well' (continues in u2058). Rapid cross-talk; turn boundaries follow the sense of the two interleaved sentences."},
    {"u": 2127, "resolved_as": "parts", "detail": "McCormick 'that you don't and you have confidence based on i don't mean' / Huang 'i don't believe' / McCormick 'i'm not trying to' / Huang 'i don't believe so' / McCormick 'but you believe you have a set of compliance ...'. Judgment call: 'i don't mean' is kept with McCormick (pairs with his 'i'm not trying to'); it could be Huang."},
    {"u": 2146, "resolved_as": "parts", "detail": "McCormick 'even trying' / Huang 'in the case of alibaba' / McCormick 'i don't know i might not have alibaba were you trying did you ...'. Judgment call: 'i don't know i might not have alibaba' is overlapped speech; it is given to McCormick (dismissing the Alibaba example before 'were you trying'), so no 'I don't know' is credited to Huang here; it could be Huang."},
    {"u": 2147, "resolved_as": "parts", "detail": "McCormick '... if i might' / Huang 'i believe we are aware of our customers customers customers' / McCormick 'okay well i don't' (continues in u2148)."},
]

roster = [
    {"name": H, "role": "Witness (CEO, NVIDIA)", "party_state": None, "first_unit": 136,
     "evidence": "u136-u138 'Chairman Scott, Ranking Member Warren, thank you for the opportunity to appear today. My name is Jensen Huang.'", "confidence": "high"},
    {"name": SCOTT, "role": "Chairman", "party_state": "R-SC", "first_unit": 8,
     "evidence": "u9 'This hearing will come to order.'; Huang u136 'Chairman Scott,'; Tillis u2268 'through the leadership of Chair Scott'", "confidence": "high"},
    {"name": WARREN, "role": "Ranking Member", "party_state": "D-MA", "first_unit": 79,
     "evidence": "u78 'Ranking Member Warren, you are now recognized for your opening statement.'; second turn u2180-u2182 'the ranking member would offer her closing comments'", "confidence": "high"},
    {"name": TILLIS, "role": "Member", "party_state": "R-NC", "first_unit": 215,
     "evidence": "u216 'Mr. Will Dillis.' / u224 'Mr. Chilis' (parliamentary inquiry); u717 'Senator Tillis.'; u2260 'Senator Tillis.'; Kennedy u966 'You let Tillis go on forever.'", "confidence": "high"},
    {"name": CRAPO, "role": "Member", "party_state": "R-ID", "first_unit": 393,
     "evidence": "u392 'Senator Grable.' — garbled; decoded as Crapo (CRAY-poh) because the chair alternates R/D in seniority order and this is the first Republican slot after the chair (followed by Reed, Rounds, Warner, Tillis...). The voice in this block matches no other questioner.", "confidence": "medium"},
    {"name": REED, "role": "Member", "party_state": "D-RI", "first_unit": 468,
     "evidence": "u467 'Senator Reid.'", "confidence": "high"},
    {"name": ROUNDS, "role": "Member; apparently also acting presiding officer for part of the vote series (u1803, u1807, u1879, u1981)", "party_state": "R-SD", "first_unit": 555,
     "evidence": "u554 'Senator Reynolds.' — misheard 'Rounds'; fits seniority order between Reed and Warner. The acting-chair lines (u1803 'We'll accept that for the record.', u1807 'And with that, Senator Also Brooks.', u1879 'Okay, and with that Senator Kramer.', u1981 'On behalf of the chairman, Senator Marino.') carry no name cue; they are given to Rounds on voice similarity only, medium confidence (see presiding_notes). The 'high' confidence applies to his question block.", "confidence": "high"},
    {"name": WARNER, "role": "Member", "party_state": "D-VA", "first_unit": 631,
     "evidence": "u630 'Senator Warner.' (u626 'Senator Warren.' is the chair's first, premature call); self-description u633 'having been in the business for 20 years', u707 'as a former CEO myself'; Hagerty u1077 'Senator Warner just mentioned that'", "confidence": "high"},
    {"name": VH, "role": "Member", "party_state": "D-MD", "first_unit": 796,
     "evidence": "u795 'Senator Van Hollen.'; Cramer u1957 'Senator Van Hollen had this theory'", "confidence": "high"},
    {"name": KENNEDY, "role": "Member", "party_state": "R-LA", "first_unit": 881,
     "evidence": "u877 and u880 'Senator Kennedy.'", "confidence": "high"},
    {"name": CCM, "role": "Member", "party_state": "D-NV", "first_unit": 989,
     "evidence": "u988 'Senator Cortez-Vasto.'; Gallego u1520 'answering questions to Senator Cortez Masto'", "confidence": "high"},
    {"name": HAGERTY, "role": "Member", "party_state": "R-TN", "first_unit": 1067,
     "evidence": "u1066 'Senator Haggerty.'", "confidence": "high"},
    {"name": WARNOCK, "role": "Member", "party_state": "D-GA", "first_unit": 1156,
     "evidence": "u1155 'Senator Ornard, the time is yours.' — NOT Warner (who already questioned at u631, and whose voice is different): the speaker says u1192 'I'm a preacher, but your sins are not why we're here' and the chair answers u1246 'I know you're a preacher brother'", "confidence": "high"},
    {"name": LUMMIS, "role": "Member", "party_state": "R-WY", "first_unit": 1250,
     "evidence": "u1249 'Senator Lummis, the floor is yours.'; u1327 'Thank you, Senator Lim.'", "confidence": "high"},
    {"name": KIM, "role": "Member", "party_state": "D-NJ", "first_unit": 1330,
     "evidence": "u1329 'Senator Kim.'; Warren u2243 'I heard you tell Senator Kim'", "confidence": "high"},
    {"name": BRITT, "role": "Member", "party_state": "R-AL", "first_unit": 1393,
     "evidence": "u1392 'Senator Britton.'; u1481 'Senator Britt, are you finished?'", "confidence": "high"},
    {"name": GALLEGO, "role": "Member", "party_state": "D-AZ", "first_unit": 1487,
     "evidence": "u1486 'Senator Gallego.'", "confidence": "high"},
    {"name": RICKETTS, "role": "Member", "party_state": "R-NE", "first_unit": 1585,
     "evidence": "u1584 'Ricketts.'; u1649/u1652 'Senator Ricketts, thank you ... I'm going to use your time right now Senator Ricketts.'", "confidence": "high"},
    {"name": LBR, "role": "Member", "party_state": "D-DE", "first_unit": 1656,
     "evidence": "u1656 'next is senator but Rochester' (her 'thank you' begins at the end of u1656); u1690 'when I came to the House of Representatives as a House member and even as a senator'", "confidence": "high"},
    {"name": BANKS, "role": "Member", "party_state": "R-IN", "first_unit": 1724,
     "evidence": "u1723 'Next will be Senator Banks.'; u1755 'The GAIN AI bill last year that I introduced'; Moreno u2001/u2030 'Senator Banks just said'", "confidence": "high"},
    {"name": ALSO, "role": "Member", "party_state": "D-MD", "first_unit": 1808,
     "evidence": "u1807 'And with that, Senator Also Brooks.'", "confidence": "high"},
    {"name": CRAMER, "role": "Member", "party_state": "R-ND", "first_unit": 1880,
     "evidence": "u1879 'Okay, and with that Senator Kramer.'; Moreno u2001 'what senator kramer just said'", "confidence": "high"},
    {"name": MORENO, "role": "Member; apparently also the unnamed member who objects to the form of Tillis's subpoena motion (u2278-u2288, u2292, u2303-u2305)", "party_state": "R-OH", "first_unit": 1982,
     "evidence": "u1981 'On behalf of the chairman, Senator Marino.' The objector in the closing motion debate (u2278 'Mr. Chairman, the piece of paper that we were just handed...') is never named; he is given to Moreno on voice similarity only (0.90-0.94 to Moreno's question block on every unit over 5 s, next-best senator <= 0.88), consistent with the content (Tillis answers him 'Maybe Democrats change their mind'); medium-high confidence. The 'high' confidence applies to his question block.", "confidence": "high"},
    {"name": MCC, "role": "Member", "party_state": "R-PA", "first_unit": 2064,
     "evidence": "u2063 'Senator McCormick, the floor is yours.'; u2112 'I've been a CEO'; named by the chair at u259 ('McCormick, Banks, Ricketts')", "confidence": "high"},
]

hearing = {
    "committee": "U.S. Senate Committee on Banking, Housing, and Urban Affairs",
    "chair": SCOTT,
    "ranking_member": WARREN,
    "presiding_notes": (
        "Chairman Scott presides from the gavel (u9) to adjournment (u2325) except for a stretch during the floor vote series "
        "(he had announced votes for ~11:45 and that the hearing would continue through them). Text cue: u1981 (2:49:37) 'On "
        "behalf of the chairman, Senator Marino' — someone other than the chair recognizes Moreno. The acting presider is never "
        "named. On voice similarity (voice_embeddings.npy, used only as a cross-check) the four recognition/housekeeping lines "
        "u1803 (2:37:06 'We'll accept that for the record.'), u1807 ('And with that, Senator Also Brooks.'), u1879 (2:43:22 "
        "'Okay, and with that Senator Kramer.') and u1981 all sit closest to Sen. Mike Rounds (pooled 0.96 vs 0.91 for the "
        "next-best senator; Scott is not in the top four), so they are attributed to Rounds with medium confidence. Scott is "
        "still in the chair at u1722-u1723 (2:30:02 'Next will be Senator Banks.') and is back by u2063 (2:56:57 'Senator "
        "McCormick, the floor is yours.'); both match his voice and phrasing. So the gavel was with the acting presider from "
        "some point after 2:30 until some point before 2:57. If you want a strictly text-only attribution, relabel u1803, "
        "u1807, u1879 and u1981 as 'Unidentified senator A'."
    ),
    "notes": (
        "Structure: pre-roll silence (u0-u7); Scott opening statement (u8-u78); Warren opening statement (u79-u127); oath (u128-u135); "
        "Huang oral statement (u136-u214, ~7 min, chair's '15 seconds' warning inside u197); Tillis parliamentary inquiry about a "
        "subpoena for Commerce Secretary Lutnick for the hearing on the 17th (u215-u234), deferred by the chair (u235-u240). One round "
        "of questions, 6 minutes each (chair's announcement u241-u243), alternating R/D by seniority: Scott, Warren, Crapo, Reed, "
        "Rounds, Warner, Tillis (second parliamentary inquiry u719-u733), Van Hollen, Kennedy, Cortez Masto, Hagerty, Warnock, Lummis, "
        "Kim, Britt, Gallego, Ricketts, Blunt Rochester, Banks, Alsobrooks, Cramer, Moreno, McCormick. No recess: a floor vote series "
        "began around 11:45 and the hearing continued through it. No formal second round, but Warren used her closing-statement time "
        "for follow-up questions (u2182-u2258). Then Tillis's motion to authorize a subpoena for Secretary Lutnick (u2259-u2276), an "
        "objection from a member who is never named (attributed to Moreno by voice; for a strictly text-only attribution relabel "
        "u2278-u2288, u2292 and u2303-u2305 as 'Unidentified senator B'), a voice vote (u2317-u2319), housekeeping and adjournment "
        "(u2320-u2325). u2326-u2327 ('Thank you.') are post-adjournment silence artifacts like the pre-roll, labeled Other. "
        "Tina Smith is the only member on the hint list who never appears. "
        "Method: speakers were worked out from the text (recognition cues, forms of address, question/answer logic). The per-unit "
        "voice embeddings were then used as a cross-check only: on units of 2.5 s or more, the text-based speaker is also the "
        "nearest voice centroid for 1318 of 1343 units (601 of 604 at 6 s or more), the rest being near-ties or cross-talk. The cross-check changed a handful "
        "of short-unit calls, identified the acting presider and the unnamed objector, and moved u2305 from Tillis to Moreno. Voice "
        "similarity is unreliable below about 1 s, so short answers rest on context. "
        "'Yes, sir.' lines that are NOT Huang: u218 (Scott to Tillis), u1482 (Britt to the chair). Echoes of Huang's short answers by "
        "the questioner (kept with the senator): u1498 'No, sir.', u1519 'Recent.', u1524 'That's recent.', u1557 'Holding company.' "
        "(all Gallego), u1817 'You don't recall?' (Alsobrooks). "
        "The extra key 'multi_speaker_units' lists the units with three or more speaker turns; each is now split exactly with the "
        "multi-part 'parts' form in 'splits' (this includes Huang's 'no ma'am' in u1814 and his 'no I resigned' / 'I resigned' in u1594), "
        "and its entry records the reading and any judgment call. The extra key 'uncertain' lists units whose attribution is a judgment call."
    ),
}

uncertain = [
    {"u": 548, "assigned": SCOTT, "alt": REED, "why": "'And a short answer.' between Reed's 'Final question.' and 'Short answer.'; read as the chair's condition (voice agrees), could be Reed himself."},
    {"u": 601, "assigned": H, "alt": ROUNDS, "why": "'What was the explanation?' — reads like the senator's follow-up, but the voice label is J, it runs straight into Huang's answer and the voice is not Rounds's; left as Huang restating the question."},
    {"u": 656, "assigned": WARNER, "alt": H, "why": "'Wasn't that long ago.' 2 s after Warner's 'When did you first learn...' and 2 s before Huang's 'On TV...'; read as Warner prodding, could be the start of Huang's answer."},
    {"u": 700, "assigned": H, "alt": WARNER, "why": "Stray 'Sir.' after Huang's 'Never, sir.'"},
    {"u": 716, "assigned": SCOTT, "alt": H, "why": "'Thank you, sir.' at the end of Warner's time, same second as 'Senator Tillis.'; read as the chair cutting Warner off."},
    {"u": 727, "assigned": TILLIS, "alt": "Sen. Tim Scott or an off-mic quip by another senator", "why": "'You can take a break after I finish.' follows Tillis's sentence without a gap but the voice is off-mic and matches neither Tillis nor Scott well."},
    {"u": 771, "assigned": H, "alt": TILLIS, "why": "'United States, United States.' — fragment as Tillis cuts in on Huang's answer."},
    {"u": 797, "assigned": VH, "alt": H, "why": "'Thank you, sir.' immediately after Van Hollen's 'Thank you, Mr. Chairman.'"},
    {"u": 878, "assigned": H, "alt": VH, "why": "'It is very clear that the supply chain is extremely complicated.' — Huang's talking point, spoken over the chair calling Kennedy; the voice is not Van Hollen's on-mic voice."},
    {"u": 902, "assigned": H, "alt": KENNEDY, "why": "'But it doesn't change the fact...' — read as Huang continuing u901 before Kennedy cuts in."},
    {"u": 968, "assigned": SCOTT, "alt": TILLIS, "why": "'It only felt like forever.' — retort to Kennedy's 'You let Tillis go on forever.' (u967 'Last question.' is Kennedy by voice)."},
    {"u": 981, "assigned": TILLIS, "alt": SCOTT, "why": "'Chair, Parliamentary Inquiry.' and u983 'Six minutes and 30 seconds.' — Tillis's catchphrase used as a joke, off-mic; u983 could be the chair answering. u984-u987 ('Thank you, Mr. Chair. / Mr. Cortez. / I'm sorry. / I apologize, Mr. Chair.') are left with Kennedy (voice agrees): he seems to be apologizing to Cortez Masto for running over."},
    {"u": 1119, "assigned": "split", "alt": HAGERTY, "why": "Trailing 'yes' read as Huang answering 'I'd like to continue this conversation'; could be Hagerty."},
    {"u": 1244, "assigned": SCOTT, "alt": WARNOCK, "why": "'You gave me six minutes and you use seven.' read as the chair's 'I gave you six minutes and you used seven'."},
    {"u": 1245, "assigned": WARNOCK, "alt": SCOTT, "why": "'Dougie Fresh, do you know that reference?' — banter about 'six minutes'; voice is closer to Warnock than to Scott, text fits either."},
    {"u": 1322, "assigned": H, "alt": LUMMIS, "why": "'That would be a great pleasure for' — a male voice, read as Huang finishing his offer to come back and report."},
    {"u": 1326, "assigned": SCOTT, "alt": H, "why": "'Yes.' between Lummis's thanks and the chair's 'Thank you, Senator Lim.'; u1328 'Thanks.' also left with the chair (could be Lummis or Huang). Both are too short for any voice evidence."},
    {"u": 1420, "assigned": H, "alt": BRITT, "why": "'And that's very important to differentiate.' — a male voice; Huang's distinction between previous-generation and latest chips; Britt then insists 'So that's a yes.'"},
    {"u": 1484, "assigned": H, "alt": BRITT, "why": "Second 'Yes, sir.' (0.2 s) after Britt's 'Yes, sir. Thank you.'; u1485 'Thank you.' is the chair."},
    {"u": 1498, "assigned": GALLEGO, "alt": H, "why": "Second 'No, sir.' read as Gallego echoing Huang's u1497 answer (he echoes answers repeatedly); could be Huang repeating himself."},
    {"u": 1556, "assigned": H, "alt": GALLEGO, "why": "First 'Holding company.' read as Huang asking; the second (u1557) is clearly Gallego."},
    {"u": 1560, "assigned": H, "alt": GALLEGO, "why": "'Never heard of that.' voice label J but p=0.11; could be a Gallego echo, but the voice is not Gallego's on-mic voice, so left as Huang."},
    {"u": 1583, "assigned": SCOTT, "alt": GALLEGO, "why": "'Done.' after Gallego's 'I'll go back [yield back].', just before the chair's 'Ricketts.'"},
    {"u": 1701, "assigned": "split", "alt": H, "why": "'So you don't recall know of any conversation either way.' — two voices merged: split as Blunt Rochester 'So you don't recall' / Huang 'know of any conversation either way' (her next line is 'Okay, so you don't know if...'); voice label J, so it could be Huang throughout."},
    {"u": 1706, "assigned": H, "alt": None, "why": "'I don't recall.' voiceprint 0.07 but it can only be the witness (male voice in Blunt Rochester's time)."},
    {"u": 1803, "assigned": ROUNDS, "alt": SCOTT, "why": "Acting-chair lines u1803, u1807, u1879, u1981: no name cue, attributed to Rounds by voice (see presiding_notes)."},
    {"u": 1821, "assigned": H, "alt": ALSO, "why": "'I'm not so jealous.' (garbled, probably 'I'm not, Senator, just...') leading into Huang's 'I'm unfamiliar with it. I just don't recall.'"},
    {"u": 1843, "assigned": H, "alt": ALSO, "why": "'Excuse me.' (0.3 s) as Alsobrooks interrupts; the voice is male."},
    {"u": 1885, "assigned": H, "alt": "split Cramer/Huang", "why": "Opens 'are we in an AI race with China maybe like' — either Cramer softening his 'AI war' question or Huang rephrasing it; left whole as Huang (J 0.98)."},
    {"u": 1888, "assigned": H, "alt": CRAMER, "why": "'That's correct.' after Huang's 'all of America wins the race.'"},
    {"u": 2043, "assigned": H, "alt": MORENO, "why": "'It is very difficult.' after Huang's 'We will comply with it fully.'"},
    {"u": 2155, "assigned": MCC, "alt": SCOTT, "why": "'Last question.' twice (u2155-u2156); the first may be the chair."},
    {"u": 2240, "assigned": H, "alt": WARREN, "why": "'NVIDIA is conducting.' repeated after Huang's u2239; a male voice, so Huang repeating himself rather than Warren echoing. Same for u2251 'When Megaspeed was formed.'"},
    {"u": 2278, "assigned": MORENO, "alt": "Unidentified senator B", "why": "Objector in the subpoena-motion debate (u2278-u2288, u2292, u2303-u2305): never named, attributed to Moreno by voice."},
    {"u": 2289, "assigned": TILLIS, "alt": SCOTT, "why": "u2289-u2291 'May I ask if he'll yield for a question? / If the member will yield for a question? / Well, the member will yield.' — split Tillis, Tillis, Scott by guess."},
    {"u": 2310, "assigned": TILLIS, "alt": SCOTT, "why": "'And there will be no subsequent hearing.' — Tillis adding to the chair's reading of the motion (u2310-u2312); voice agrees."},
]

# ---------------------------------------------------------------- validation
units = {}
pat = re.compile(r"^u(\d{4}) \[(\d+:\d\d:\d\d)\] ([Jo]) (\d\.\d\d) \| (.*)$")
with open(UNITS, encoding="utf-8") as f:
    for line in f:
        line = line.rstrip("\n")
        if not line:
            continue
        m = pat.match(line)
        assert m, f"unparsed line: {line!r}"
        units[int(m.group(1))] = (m.group(2), m.group(3), float(m.group(4)), m.group(5))

max_u = max(units)
assert sorted(units) == list(range(max_u + 1)), "unit ids not contiguous"

# blocks contiguous
exp = 0
for (a, b, sp, kind) in blocks:
    assert a == exp, f"block gap/overlap at {a}, expected {exp}"
    assert b >= a
    assert kind in {"preroll", "opening statement", "witness statement", "questioning", "chair business", "closing"}
    exp = b + 1
assert exp == max_u + 1, f"blocks end at {exp - 1}, max unit {max_u}"

block_of = {}
for (a, b, sp, kind) in blocks:
    for u in range(a, b + 1):
        block_of[u] = (sp, kind)

split_units = set()
for (u, marker, first, second) in splits:
    assert u in units, u
    assert u not in ov, f"split unit {u} also overridden"
    assert u not in split_units, f"duplicate split {u}"
    split_units.add(u)
    text = units[u][3]
    n = text.count(marker)
    assert n == 1, f"split {u}: marker {marker!r} occurs {n} times in {text!r}"
    assert text.find(marker) > 0, f"split {u}: marker at position 0"
    assert first != second
for u, parts in part_splits.items():
    assert u in units, u
    assert u not in ov, f"split unit {u} also overridden"
    assert u not in split_units, f"duplicate split {u}"
    split_units.add(u)
    assert len(parts) >= 3 and parts[0][1] is None and all(m for (_, m) in parts[1:]), u
    assert all(a[0] != b[0] for a, b in zip(parts, parts[1:])), f"split {u}: two consecutive parts with the same speaker"

# The splits exactly as they are written to the JSON (old two-way form and multi-part form).
splits_json = [{"u": u, "second_speaker_starts_with": m, "first": a, "second": b} for (u, m, a, b) in splits]
splits_json += [{"u": u, "parts": [{"speaker": parts[0][0]}] + [{"starts_with": m, "speaker": sp} for (sp, m) in parts[1:]]} for u, parts in part_splits.items()]
splits_json.sort(key=lambda x: x["u"])

# Replay the loader (pipeline/05_speakers.py) on every split: markers are matched on letters and digits only,
# at a word boundary, searching after the start of the previous part; every marker must be found, in order.
_words = json.load(open(f"{BASE}/words.json", encoding="utf-8"))["words"]
_ujson = json.load(open(f"{BASE}/units.json", encoding="utf-8"))
key_of = lambda t: re.sub(r"[^a-z0-9]", "", t.lower())


def loader_segments(sp):
    u = _ujson[sp["u"]]
    parts = sp.get("parts") or [{"speaker": sp["first"]}, {"starts_with": sp["second_speaker_starts_with"], "speaker": sp["second"]}]
    toks = _words[u["w0"] : u["w1"]]
    cuts, pos = [(0, parts[0]["speaker"])], 0
    for part in parts[1:]:
        target = key_of(part.get("starts_with", ""))[:24]
        for j in range(pos + 1, len(toks)):
            if target and key_of("".join(t["w"] for t in toks[j : j + 12])).startswith(target):
                cuts.append((j, part["speaker"]))
                pos = j
                break
    segs = [(who, "".join(t["w"] for t in toks[c0 : nxt[0]]).strip()) for (c0, who), nxt in zip(cuts, cuts[1:] + [(len(toks), None)])]
    return parts, segs


split_segments = {}
for sp in splits_json:
    parts, segs = loader_segments(sp)
    assert len(segs) == len(parts), f"split {sp['u']}: {len(parts) - len(segs)} marker(s) not found in order"
    for part, (who, seg) in zip(parts[1:], segs[1:]):
        assert key_of(seg).startswith(key_of(part["starts_with"])[:24]), (sp["u"], part, seg)
        nw = len(part["starts_with"].split())
        assert nw <= 8 and (nw >= 3 or key_of(seg) == key_of(part["starts_with"])), f"split {sp['u']}: marker {part['starts_with']!r} shorter than 3 words but not the whole turn"
    if "parts" not in sp:  # two-way: the cut must fall where the marker sits in the unit text
        raw = _ujson[sp["u"]]["text"]
        assert key_of(segs[0][1]) == key_of(raw[: raw.find(sp["second_speaker_starts_with"])]), f"split {sp['u']}: loader cuts elsewhere"
    assert key_of("".join(seg for _, seg in segs)) == key_of(_ujson[sp["u"]]["text"]), sp["u"]
    split_segments[sp["u"]] = segs

names = {r["name"] for r in roster} | {PRE, OTHER}
for u, sp in ov.items():
    assert u in units, u
    assert sp in names, sp
for (a, b, sp, kind) in blocks:
    assert sp in names, sp
for (u, m, first, second) in splits:
    assert first in names and second in names
for u, parts in part_splits.items():
    assert all(sp in names for (sp, _) in parts), u
for r in roster:
    assert r["first_unit"] in units

# useless overrides (same as default)
for u, sp in sorted(ov.items()):
    label = units[u][1]
    default = H if label == "J" else block_of[u][0]
    assert default != sp, f"override {u} is redundant ({sp})"


def final(u):
    if u in ov:
        return ov[u]
    if units[u][1] == "J":
        return H
    return block_of[u][0]


# roster first_unit consistency: first unit where the speaker is final speaker or split participant
first_seen = {}
for u in range(max_u + 1):
    sps = [final(u)]
    if u in split_segments:
        sps = [who for who, _ in split_segments[u]]
    for sp in sps:
        first_seen.setdefault(sp, u)
for r in roster:
    fs = first_seen.get(r["name"])
    if fs != r["first_unit"]:
        print(f"NOTE roster first_unit {r['name']}: declared {r['first_unit']}, computed {fs}")

doc = {
    "hearing": hearing,
    "roster": roster,
    "blocks": [{"u0": a, "u1": b, "speaker": sp, "kind": kind} for (a, b, sp, kind) in blocks],
    "overrides": [{"u": u, "speaker": sp} for u, sp in sorted(ov.items())],
    "splits": splits_json,
    "multi_speaker_units": multi,
    "uncertain": uncertain,
}
for x in multi + uncertain:
    assert x["u"] in units

if "--write" in sys.argv:
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=1, ensure_ascii=False)
        f.write("\n")
    print("wrote", OUT)

if "--dump" in sys.argv:
    for u in range(max_u + 1):
        t, label, p, text = units[u]
        if u in split_segments:
            segs = split_segments[u]
            who = "SPLIT[" + " | ".join(w.split()[-1] for w, _ in segs) + "]"
            text = " ||| ".join(seg for _, seg in segs)
        else:
            who = final(u).replace("Sen. ", "")
        flag = "*" if u in ov else " "
        print(f"u{u:04d} [{t}] {label} {p:.2f} {flag} {who:<24.24} | {text}")

if "--splits" in sys.argv:
    for sp in splits_json:
        if "parts" in sp or "--all" in sys.argv:
            print(f"u{sp['u']:04d} [{units[sp['u']][0]}] label {units[sp['u']][1]}, block {block_of[sp['u']][0]}")
            for who, seg in split_segments[sp["u"]]:
                print(f"      {who:<28} | {seg}")

print(len(blocks), "blocks;", len(ov), "overrides;", len(splits_json), "splits, of which", len(part_splits), "multi-part; max unit", max_u)

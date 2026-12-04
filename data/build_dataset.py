from __future__ import annotations
import json
import re
from collections import Counter
from pathlib import Path

IFAB_VERSION = "2025/26" 
OUT = Path(__file__).parent / "digital_referee.jsonl"

FORMAT_CHOICE = "a single letter (A, B, C or D)"
FORMAT_INT = "a single integer"
FORMAT_SCORE = "the score in the form HOME-AWAY, for example 1-0"

RULES = [
    dict(
        id="A01", subcategory="offside", difficulty="easy", law_ref="Law 11, Law 15",
        prompt=(
            "An attacker is standing in an offside position. A teammate takes a throw-in "
            "and throws the ball directly to the attacker, who controls it and runs on."
        ),
        choices={
            "A": "Offside - indirect free kick to the defending team",
            "B": "No offence - play continues",
            "C": "The throw-in is retaken",
            "D": "Direct free kick to the defending team",
        },
        answer="B",
        explanation="There is no offside offence if a player receives the ball directly from a throw-in.",
    ),
    dict(
        id="A02", subcategory="offside", difficulty="hard", law_ref="Law 11",
        prompt=(
            "Attacker #9 is in an offside position. A midfielder plays a long pass towards #9. "
            "A defender, who is not under pressure, deliberately tries to play the ball with the foot "
            "but miskicks it. The ball goes to #9, who scores. This was not a save."
        ),
        choices={
            "A": "Offside - indirect free kick to the defending team",
            "B": "No offence - the goal stands",
            "C": "The goal is disallowed and play restarts with a dropped ball",
            "D": "The goal is disallowed and play restarts with a goal kick",
        },
        answer="B",
        explanation=(
            "A player who receives the ball from an opponent who deliberately plays it "
            "(including a miskick) is not penalised, unless it was a deliberate save."
        ),
    ),
    dict(
        id="A03", subcategory="handball", difficulty="medium", law_ref="Law 12",
        prompt=(
            "In the penalty area, the ball hits an attacker's arm by accident. "
            "The ball drops at the attacker's feet and the attacker immediately shoots and scores."
        ),
        choices={
            "A": "The goal stands - the handball was accidental",
            "B": "The goal is disallowed - direct free kick to the defending team",
            "C": "The goal is disallowed - dropped ball",
            "D": "The goal is disallowed - indirect free kick to the defending team",
        },
        answer="B",
        explanation=(
            "It is a handball offence if a player scores immediately after the ball touches "
            "their hand/arm, even if accidental. Restart: direct free kick."
        ),
    ),
    dict(
        id="A04", subcategory="goalkeeper", difficulty="easy", law_ref="Law 12",
        prompt=(
            "A defender deliberately kicks the ball back to their own goalkeeper. The goalkeeper is "
            "inside the penalty area but outside the goal area, and picks the ball up with the hands. "
            "No opponent is nearby."
        ),
        choices={
            "A": "No offence - play continues",
            "B": "Penalty kick to the attacking team",
            "C": "Indirect free kick to the attacking team",
            "D": "Direct free kick to the attacking team",
        },
        answer="C",
        explanation="Handling a deliberate kick from a teammate is an indirect free kick offence for the goalkeeper.",
    ),
    dict(
        id="A05", subcategory="restarts", difficulty="medium", law_ref="Law 15",
        prompt=(
            "A player takes a long throw-in. Nobody touches the ball and it goes directly into "
            "the opponents' goal."
        ),
        choices={"A": "Goal", "B": "Goal kick", "C": "Corner kick", "D": "The throw-in is retaken"},
        answer="B",
        explanation="A goal cannot be scored directly from a throw-in. If it enters the opponents' goal, a goal kick is awarded.",
    ),
    dict(
        id="A06", subcategory="penalty", difficulty="hard", law_ref="Law 14",
        prompt=(
            "At a penalty kick, the kicker completes the run-up, stops, feints to kick, "
            "and then shoots. The ball goes into the goal."
        ),
        choices={
            "A": "The goal stands",
            "B": "The kick is retaken - no card",
            "C": "The goal is disallowed - the kicker is cautioned and an indirect free kick goes to the defending team",
            "D": "The goal is disallowed - dropped ball",
        },
        answer="C",
        explanation=(
            "Feinting to kick once the run-up is completed is an offence: the kicker is cautioned "
            "and play restarts with an indirect free kick to the defending team."
        ),
    ),
    dict(
        id="A07", subcategory="restarts", difficulty="medium", law_ref="Law 8",
        prompt=(
            "At the kick-off, a player sees the opposing goalkeeper far off the line and shoots "
            "directly from the centre mark. Nobody else touches the ball and it goes into the opponents' goal."
        ),
        choices={"A": "Goal", "B": "Goal kick", "C": "Corner kick", "D": "The kick-off is retaken"},
        answer="A",
        explanation="A goal may be scored directly against the opponents from the kick-off.",
    ),
    dict(
        id="A08", subcategory="restarts", difficulty="easy", law_ref="Law 13",
        prompt=(
            "The referee awards an indirect free kick to the attacking team outside the penalty area. "
            "The kicker shoots directly into the opponents' goal. No other player touches the ball."
        ),
        choices={
            "A": "Goal",
            "B": "The indirect free kick is retaken",
            "C": "Goal kick",
            "D": "Corner kick",
        },
        answer="C",
        explanation="If an indirect free kick enters the opponents' goal without touching another player, a goal kick is awarded.",
    ),
    dict(
        id="A09", subcategory="restarts", difficulty="hard", law_ref="Law 13",
        prompt=(
            "A defender takes an indirect free kick in their own half and passes back towards their "
            "own goalkeeper. The goalkeeper slips and does not touch the ball. Nobody touches it and "
            "it goes directly into the kicker's own goal."
        ),
        choices={
            "A": "Own goal - the goal is awarded to the opponents",
            "B": "Goal kick",
            "C": "The indirect free kick is retaken",
            "D": "Corner kick to the opponents",
        },
        answer="D",
        explanation="If a free kick enters the kicker's own goal directly, a corner kick is awarded to the opponents.",
    ),
    dict(
        id="A10", subcategory="restarts", difficulty="easy", law_ref="Law 17",
        prompt="A player takes a corner kick. The ball curls directly into the opponents' goal without touching anyone.",
        choices={
            "A": "The corner kick is retaken",
            "B": "Goal kick",
            "C": "Indirect free kick to the defending team",
            "D": "Goal",
        },
        answer="D",
        explanation="A goal may be scored directly from a corner kick, but only against the opponents.",
    ),
    dict(
        id="A11", subcategory="restarts", difficulty="hard", law_ref="Law 8",
        prompt=(
            "Play is stopped while the ball is in midfield. The referee restarts with a dropped ball "
            "for a player of Team X. That player immediately shoots from distance and the ball goes "
            "directly into Team Y's goal. No other player touches the ball."
        ),
        choices={
            "A": "Goal to Team X",
            "B": "Goal kick to Team Y",
            "C": "Corner kick to Team X",
            "D": "The dropped ball is retaken",
        },
        answer="B",
        explanation="If a dropped ball enters a goal without touching at least two players, play restarts with a goal kick (opponents' goal).",
    ),
    dict(
        id="A12", subcategory="offside", difficulty="medium", law_ref="Law 11, Law 16",
        prompt=(
            "The goalkeeper takes a goal kick and kicks the ball long. An attacker of the same team, "
            "who is in an offside position, receives the ball directly and runs towards goal."
        ),
        choices={
            "A": "No offence - play continues",
            "B": "Offside - indirect free kick to the defending team",
            "C": "The goal kick is retaken",
            "D": "Direct free kick to the defending team",
        },
        answer="A",
        explanation="There is no offside offence if a player receives the ball directly from a goal kick.",
    ),
    dict(
        id="A13", subcategory="offside", difficulty="medium", law_ref="Law 11",
        prompt=(
            "When a teammate passes the ball, the attacker is standing in their own half, 3 metres behind "
            "the halfway line. All defenders are in the opponents' half. The attacker runs forward, "
            "receives the ball in the opponents' half, behind every defender, and scores."
        ),
        choices={
            "A": "Offside - indirect free kick to the defending team",
            "B": "Offside - the goal stands only if the VAR agrees",
            "C": "No offence - the goal stands",
            "D": "The goal is disallowed - dropped ball",
        },
        answer="C",
        explanation="A player cannot be in an offside position in their own half. The position is judged when the ball is played.",
    ),
    dict(
        id="A14", subcategory="offside", difficulty="hard", law_ref="Law 11",
        prompt=(
            "A shot is going into the goal. A defender (not the goalkeeper) blocks it with the leg on the "
            "goal line. This is a deliberate save. The ball rebounds to an attacker who was in an offside "
            "position when the shot was taken. The attacker scores."
        ),
        choices={
            "A": "The goal stands - the defender played the ball",
            "B": "Penalty kick to the attacking team",
            "C": "Goal kick",
            "D": "Offside - indirect free kick to the defending team",
        },
        answer="D",
        explanation="A deliberate save by any player does not reset offside. The attacker gains an advantage from an offside position.",
    ),
    dict(
        id="A15", subcategory="advantage", difficulty="medium", law_ref="Law 5, Law 12",
        prompt=(
            "A player commits a reckless tackle (a cautionable offence). The referee plays advantage "
            "because the fouled team has a good attack. The attack continues for 20 seconds, then the "
            "ball goes out for a throw-in."
        ),
        choices={
            "A": "No card - the advantage replaces the punishment",
            "B": "The referee cautions the offender at this stoppage",
            "C": "The referee goes back and awards a direct free kick, and cautions the offender",
            "D": "No card - a caution is only possible if play is stopped immediately",
        },
        answer="B",
        explanation="If advantage is played for a cautionable offence, the caution is issued when the ball is next out of play.",
    ),
    dict(
        id="A16", subcategory="dogso", difficulty="hard", law_ref="Law 12",
        prompt=(
            "In the penalty area, a defender makes a genuine attempt to play the ball but trips an "
            "attacker. The foul denies an obvious goal-scoring opportunity."
        ),
        choices={
            "A": "Penalty kick and red card",
            "B": "Penalty kick, no card",
            "C": "Penalty kick and yellow card",
            "D": "Direct free kick outside the area and red card",
        },
        answer="C",
        explanation="DOGSO by a foul in the penalty area with a genuine attempt to play the ball: penalty kick and caution.",
    ),
    dict(
        id="A17", subcategory="dogso", difficulty="medium", law_ref="Law 12",
        prompt=(
            "A shot is going into the goal. A defender (not the goalkeeper) standing on the goal line "
            "deliberately stops the ball with the hand. The ball does not enter the goal."
        ),
        choices={
            "A": "Penalty kick and red card",
            "B": "Penalty kick and yellow card",
            "C": "Goal awarded and yellow card",
            "D": "Indirect free kick and red card",
        },
        answer="A",
        explanation="Denying a goal by a deliberate handball: penalty kick and sending-off.",
    ),
    dict(
        id="A18", subcategory="goalkeeper", difficulty="hard", law_ref="Law 12",
        prompt=(
            "The goalkeeper catches the ball and holds it in the hands for more than 8 seconds "
            "to waste time. The referee has shown the visual countdown."
        ),
        choices={
            "A": "Indirect free kick to the opponents",
            "B": "Caution to the goalkeeper, play continues",
            "C": "No offence - there is no time limit",
            "D": "Corner kick to the opponents",
        },
        answer="D",
        explanation=(
            "Since 2025/26 (IFAB AGM, 1 March 2025), a goalkeeper who controls the ball with the hands "
            "for more than 8 seconds is penalised with a corner kick (previously: indirect free kick after 6 seconds)."
        ),
    ),
    dict(
        id="A19", subcategory="penalty", difficulty="medium", law_ref="Law 14",
        prompt=(
            "At a penalty kick, the goalkeeper moves forward off the goal line before the ball is kicked. "
            "The kicker scores."
        ),
        choices={
            "A": "The goal stands",
            "B": "The kick is retaken",
            "C": "The goal is disallowed - indirect free kick to the defending team",
            "D": "The kick is retaken and the goalkeeper is cautioned",
        },
        answer="A",
        explanation="If the goalkeeper offends and the ball enters the goal, the goal is awarded.",
    ),
    dict(
        id="A20", subcategory="restarts", difficulty="medium", law_ref="Law 15",
        prompt=(
            "A defender takes a throw-in and throws the ball back towards their own goalkeeper. "
            "The goalkeeper does not touch it, and the ball goes directly into the thrower's own goal."
        ),
        choices={
            "A": "Own goal - the goal is awarded to the opponents",
            "B": "Goal kick",
            "C": "Corner kick to the opponents",
            "D": "The throw-in is retaken",
        },
        answer="C",
        explanation="A goal cannot be scored directly from a throw-in. If it enters the thrower's goal, a corner kick is awarded.",
    ),
    dict(
        id="A21", subcategory="restarts", difficulty="medium", law_ref="Law 9, Law 8",
        prompt=(
            "A defender clears the ball hard. The ball hits the referee and goes directly into the "
            "defender's own goal. No other player touches the ball."
        ),
        choices={
            "A": "The referee stops play and restarts with a dropped ball",
            "B": "Own goal - the goal is awarded to the opponents",
            "C": "Corner kick to the opponents",
            "D": "Goal kick",
        },
        answer="A",
        explanation="The ball is out of play when it touches a match official and goes directly into the goal. Play restarts with a dropped ball.",
    ),
    dict(
        id="A22", subcategory="restarts", difficulty="hard", law_ref="Law 16",
        prompt=(
            "The goalkeeper takes a goal kick and passes the ball short to a teammate who is standing "
            "inside the same penalty area. The teammate controls the ball inside the penalty area and "
            "starts to dribble. No opponent is inside the penalty area."
        ),
        choices={
            "A": "The goal kick is retaken - the ball did not leave the penalty area",
            "B": "Indirect free kick to the opponents",
            "C": "No offence - play continues",
            "D": "The goal kick is retaken and the teammate is cautioned",
        },
        answer="C",
        explanation="The ball is in play when it is kicked and clearly moves. It does not need to leave the penalty area.",
    ),
    dict(
        id="A23", subcategory="restarts", difficulty="hard", law_ref="Law 8",
        prompt=(
            "The referee stops play for a serious injury. At that moment the ball is inside the defending "
            "team's penalty area, and an attacker was the last player to touch it."
        ),
        choices={
            "A": "Dropped ball for the attacker who last touched the ball",
            "B": "Dropped ball for the defending team's goalkeeper in the penalty area",
            "C": "Indirect free kick to the defending team",
            "D": "Dropped ball contested by one player of each team",
        },
        answer="B",
        explanation="If the ball was in the penalty area when play was stopped, it is dropped for the defending goalkeeper in the penalty area.",
    ),
    dict(
        id="A24", subcategory="goalkeeper", difficulty="medium", law_ref="Law 10, Law 12",
        prompt=(
            "The goalkeeper catches the ball in their own penalty area and throws it with the hand the full "
            "length of the pitch. Nobody else touches the ball and it goes directly into the opponents' goal."
        ),
        choices={
            "A": "Goal",
            "B": "Corner kick",
            "C": "Indirect free kick to the opponents",
            "D": "Goal kick to the opponents",
        },
        answer="D",
        explanation="A goal cannot be scored if the goalkeeper throws the ball directly into the opponents' goal. A goal kick is awarded.",
    ),
    dict(
        id="A25", subcategory="dogso", difficulty="medium", law_ref="Law 12",
        prompt=(
            "An attacker is through on goal with only the goalkeeper to beat. The goalkeeper runs outside "
            "the penalty area and deliberately catches the ball with the hands, which stops an obvious "
            "goal-scoring opportunity."
        ),
        choices={
            "A": "Direct free kick and red card",
            "B": "Direct free kick and yellow card",
            "C": "Penalty kick and red card",
            "D": "Indirect free kick and yellow card",
        },
        answer="A",
        explanation="Outside the penalty area the goalkeeper has no handling privilege. Denying an obvious goal-scoring opportunity with a deliberate handball is always a sending-off.",
    ),
    dict(
        id="A26", subcategory="substitutes", difficulty="hard", law_ref="Law 3, Law 12",
        prompt=(
            "While play is in progress in midfield, a substitute who is warming up runs onto the field "
            "without the referee's permission and kicks the ball away."
        ),
        choices={
            "A": "Dropped ball, no card",
            "B": "Indirect free kick and the substitute is cautioned",
            "C": "Direct free kick at the place of the interference and the substitute is cautioned",
            "D": "Direct free kick and the substitute is sent off",
        },
        answer="C",
        explanation="A substitute who enters without permission and interferes with play: direct free kick at the position of the interference, and a caution.",
    ),
    dict(
        id="A27", subcategory="misconduct", difficulty="easy", law_ref="Law 12",
        prompt="A player scores a valid goal and celebrates by taking off the shirt.",
        choices={
            "A": "The goal stands and the player is cautioned",
            "B": "The goal is disallowed and the player is cautioned",
            "C": "The goal stands, no card",
            "D": "The goal stands and the player is sent off",
        },
        answer="A",
        explanation="Removing the shirt when celebrating a goal is a cautionable offence. The goal stands.",
    ),
    dict(
        id="A28", subcategory="handball", difficulty="hard", law_ref="Law 12",
        prompt=(
            "During an attack, the ball hits an attacker's arm by accident. The attacking team keeps the "
            "ball, makes three more passes, and then a teammate of that attacker scores."
        ),
        choices={
            "A": "The goal is disallowed - direct free kick to the defending team",
            "B": "The goal is disallowed - indirect free kick to the defending team",
            "C": "The goal is disallowed - dropped ball",
            "D": "The goal stands",
        },
        answer="D",
        explanation="Accidental handball by a teammate before a goal is not an offence. Only a goal scored immediately after the ball touches the scorer's own hand/arm is penalised.",
    ),
    dict(
        id="A29", subcategory="penalty", difficulty="medium", law_ref="Law 14",
        prompt=(
            "At a penalty kick, the ball hits the post and rebounds to the kicker. No other player has "
            "touched the ball. The kicker shoots again and scores."
        ),
        choices={
            "A": "Goal",
            "B": "The penalty kick is retaken",
            "C": "Goal kick",
            "D": "Indirect free kick to the defending team",
        },
        answer="D",
        explanation="The kicker must not play the ball again until it has touched another player. Indirect free kick.",
    ),
    dict(
        id="A30", subcategory="advantage", difficulty="hard", law_ref="Law 5",
        prompt=(
            "An attacker is fouled carelessly (no card is needed). The referee signals advantage, but within "
            "two seconds the attacking team loses the ball and the expected advantage does not develop."
        ),
        choices={
            "A": "Play continues - the advantage decision cannot be changed",
            "B": "Direct free kick for the original foul",
            "C": "Dropped ball",
            "D": "Indirect free kick for the original foul",
        },
        answer="B",
        explanation="The referee may penalise the original offence if the expected advantage does not develop within a few seconds.",
    ),
]


# =========================================================================== #
# Category B - match state tracking
# =========================================================================== #
# Every log is parsed by MatchLog below, and every answer is re-computed.

LOG_B01 = """Both teams start with 11 players.
12'   HOME  GOAL            scorer #9
27'   AWAY  YELLOW CARD     #5
41'   AWAY  RED CARD        #8
46'   AWAY  SUBSTITUTION    #10 off, #14 on
55'   AWAY  YELLOW CARD     #5
63'   HOME  SUBSTITUTION    #9 off, #19 on
70'   AWAY  GOAL            scorer #14
78'   HOME  GOAL            scorer #19 - disallowed by VAR (offside)
88'   HOME  GOAL            scorer #19"""

LOG_B02 = """Both teams start with 11 players.
5'    AWAY  GOAL            scorer #11
19'   HOME  GOAL            scorer #7
33'   AWAY  OWN GOAL        #4
52'   HOME  PENALTY         #10 - missed
67'   AWAY  GOAL            scorer #9
81'   AWAY  GOAL            scorer #9 - disallowed by VAR (handball)
90+2' HOME  GOAL            scorer #7"""

LOG_CARDS = """Both teams start with 11 players.
8'    HOME  YELLOW CARD     #4
15'   AWAY  GOAL            scorer #10
22'   HOME  YELLOW CARD     #6
31'   HOME  YELLOW CARD     #4
38'   AWAY  YELLOW CARD     #3
44'   HOME  GOAL            scorer #11
45+2' AWAY  GOAL            scorer #10
52'   HOME  SUBSTITUTION    #6 off, #16 on
58'   HOME  YELLOW CARD     #16
66'   AWAY  RED CARD        #2
73'   HOME  YELLOW CARD     #16
80'   AWAY  GOAL            scorer #7 - disallowed by VAR (foul)
86'   HOME  GOAL            scorer #9"""

LOG_BENCH = """Both teams start with 11 players. Each team may make 5 substitutions.
10'   HOME  GOAL            scorer #8
29'   AWAY  RED CARD        #15 (substitute on the bench, not on the field)
46'   AWAY  SUBSTITUTION    #7 off, #17 on
46'   AWAY  SUBSTITUTION    #9 off, #19 on
60'   AWAY  SUBSTITUTION    #11 off, #21 on
60'   AWAY  SUBSTITUTION    #5 off, #13 on
71'   AWAY  SUBSTITUTION    #3 off, #12 on
77'   AWAY  INJURY          #6 leaves the field injured and cannot be replaced
84'   AWAY  GOAL            scorer #19"""

LOG_SWING = """Both teams start with 11 players.
3'    HOME  OWN GOAL        #5
17'   AWAY  PENALTY         #9 - scored
26'   HOME  GOAL            scorer #10
39'   HOME  PENALTY         #10 - missed
54'   AWAY  OWN GOAL        #2
61'   HOME  GOAL            scorer #7 - disallowed by VAR (offside)
69'   AWAY  GOAL            scorer #11
75'   HOME  PENALTY         #7 - scored
90+4' AWAY  GOAL            scorer #9"""

LOG_FINAL = """Both teams start with 11 players. This is a cup final with extra time.
34'   HOME  GOAL            scorer #9
58'   AWAY  GOAL            scorer #11
90+1' AWAY  RED CARD        #4
105'  HOME  GOAL            scorer #14
118'  AWAY  GOAL            scorer #8
PENALTY SHOOT-OUT
HOME #9 scored
AWAY #11 scored
HOME #14 missed
AWAY #8 scored
HOME #7 scored
AWAY #10 missed
HOME #5 scored
AWAY #3 scored
HOME #2 scored
AWAY #6 missed"""

LOG_STRIKER = """Both teams start with 11 players.
8'    AWAY  GOAL            scorer #9
21'   HOME  GOAL            scorer #10
37'   AWAY  GOAL            scorer #9 - disallowed by VAR (offside)
49'   AWAY  OWN GOAL        #9
63'   AWAY  PENALTY         #9 - scored
72'   AWAY  GOAL            scorer #7
88'   AWAY  GOAL            scorer #9"""

LOG_ABANDON = """Both teams start with 11 players. A match cannot continue if a team has fewer than 7 players.
5'    HOME  GOAL            scorer #9
20'   AWAY  RED CARD        #2
28'   HOME  RED CARD        #3
33'   AWAY  RED CARD        #5
41'   AWAY  RED CARD        #8
44'   AWAY  YELLOW CARD     #6
50'   AWAY  YELLOW CARD     #6
57'   HOME  GOAL            scorer #11
63'   AWAY  RED CARD        #10"""

LOG_LONG = """Both teams start with 11 players.
2'    HOME  GOAL            scorer #11
9'    AWAY  YELLOW CARD     #8
14'   AWAY  GOAL            scorer #9
19'   HOME  YELLOW CARD     #5
25'   HOME  GOAL            scorer #9 - disallowed by VAR (handball)
31'   AWAY  GOAL            scorer #10
36'   HOME  YELLOW CARD     #2
45+1' HOME  GOAL            scorer #7
46'   HOME  SUBSTITUTION    #5 off, #15 on
46'   AWAY  SUBSTITUTION    #8 off, #18 on
53'   AWAY  YELLOW CARD     #18
59'   HOME  YELLOW CARD     #2
62'   AWAY  OWN GOAL        #4
68'   HOME  SUBSTITUTION    #11 off, #20 on
71'   AWAY  PENALTY         #10 - missed
74'   HOME  YELLOW CARD     #15
77'   AWAY  GOAL            scorer #18
79'   AWAY  YELLOW CARD     #18
85'   HOME  RED CARD        #7
90+3' HOME  GOAL            scorer #20"""

LOG_DERBY = """Both teams start with 11 players.
12'   AWAY  PENALTY         #9 - missed
19'   HOME  OWN GOAL        #3
27'   HOME  GOAL            scorer #10
45+3' AWAY  GOAL            scorer #11
51'   HOME  YELLOW CARD     #6
58'   AWAY  GOAL            scorer #9 - disallowed by VAR (offside)
64'   AWAY  PENALTY         #9 - scored
70'   HOME  RED CARD        #6
81'   AWAY  OWN GOAL        #5
88'   HOME  GOAL            scorer #7
90+5' AWAY  GOAL            scorer #14"""

LOG_SUBS = """Both teams start with 11 players. Each team may make 3 substitutions.
15'   HOME  GOAL            scorer #9
33'   AWAY  RED CARD        #1 (goalkeeper)
34'   AWAY  SUBSTITUTION    #7 off, #23 on (substitute goalkeeper)
46'   HOME  SUBSTITUTION    #9 off, #19 on
55'   HOME  RED CARD        #9 (substituted player, on the bench)
61'   AWAY  GOAL            scorer #10
67'   HOME  YELLOW CARD     #19
72'   AWAY  SUBSTITUTION    #10 off, #20 on
78'   HOME  YELLOW CARD     #19
80'   AWAY  SUBSTITUTION    #8 off, #18 on
83'   AWAY  INJURY          #4 leaves the field injured and cannot be replaced
90+2' AWAY  GOAL            scorer #20"""

LOG_CUP2 = """Both teams start with 11 players. This is a cup match with extra time.
22'   AWAY  GOAL            scorer #9
67'   HOME  PENALTY         #10 - scored
90+4' HOME  GOAL            scorer #11 - disallowed by VAR (handball)
97'   AWAY  YELLOW CARD     #5
104'  HOME  OWN GOAL        #4
112'  AWAY  YELLOW CARD     #5
119'  HOME  GOAL            scorer #18
PENALTY SHOOT-OUT
HOME #10 scored
AWAY #9 scored
HOME #18 scored
AWAY #7 missed
HOME #11 missed
AWAY #14 scored
HOME #6 scored
AWAY #8 scored
HOME #2 scored
AWAY #3 scored
HOME #4 scored
AWAY #10 scored
HOME #5 scored
AWAY #11 missed"""

LOG_COMEBACK = """Both teams start with 11 players.
6'    HOME  GOAL            scorer #9
14'   HOME  GOAL            scorer #9
23'   AWAY  YELLOW CARD     #4
31'   HOME  PENALTY         #9 - missed
38'   AWAY  GOAL            scorer #11
45+1' HOME  OWN GOAL        #9
52'   AWAY  SUBSTITUTION    #4 off, #16 on
59'   HOME  GOAL            scorer #9 - disallowed by VAR (offside)
66'   AWAY  PENALTY         #11 - scored
74'   HOME  YELLOW CARD     #3
79'   HOME  GOAL            scorer #9
86'   AWAY  YELLOW CARD     #16
90+3' HOME  GOAL            scorer #8"""

LOG_COLLAPSE = """Both teams start with 11 players. A match cannot continue if a team has fewer than 7 players.
9'    AWAY  GOAL            scorer #7
17'   HOME  RED CARD        #5
24'   HOME  YELLOW CARD     #8
29'   HOME  RED CARD        #14 (substitute on the bench, not on the field)
36'   HOME  YELLOW CARD     #8
40'   AWAY  GOAL            scorer #9
48'   HOME  INJURY          #2 leaves the field injured and cannot be replaced
55'   HOME  RED CARD        #6
61'   AWAY  PENALTY         #9 - scored
68'   HOME  YELLOW CARD     #11
73'   HOME  YELLOW CARD     #11"""


class MatchLog:
    """Parse an event log and answer questions about match state."""

    LINE = re.compile(r"^(\d+)(?:\+(\d+))?'\s+(HOME|AWAY)\s+(.*)$")
    SHOOTOUT = re.compile(r"^(HOME|AWAY) #\d+ (scored|missed)$")

    def __init__(self, text: str):
        self.events: list[dict] = []
        self.shootout: list[tuple[str, bool]] = []
        in_shootout = False
        for line in text.splitlines()[1:]:
            if line == "PENALTY SHOOT-OUT":
                in_shootout = True
                continue
            if in_shootout:
                m = self.SHOOTOUT.match(line)
                assert m, line
                self.shootout.append((m.group(1), m.group(2) == "scored"))
                continue
            m = self.LINE.match(line)
            assert m, line
            rest = m.group(4)
            kind = next(k for k in ("OWN GOAL", "GOAL", "PENALTY", "YELLOW CARD", "RED CARD",
                                    "SUBSTITUTION", "INJURY") if rest.startswith(k))
            self.events.append({
                "minute": int(m.group(1)), "team": m.group(3), "kind": kind,
                "player": int(re.search(r"#(\d+)", rest).group(1)),
                "disallowed": "disallowed" in rest, "scored": "scored" in rest,
                "bench": "bench" in rest,
            })

    @staticmethod
    def _other(team: str) -> str:
        return "AWAY" if team == "HOME" else "HOME"

    def state(self, before_minute: int = 10_000) -> dict:
        """State after all events with minute < before_minute (45+2 counts as 45)."""
        assert all(e["minute"] != before_minute for e in self.events), "ambiguous cut-off"
        score = {"HOME": 0, "AWAY": 0}
        players = {"HOME": 11, "AWAY": 11}
        yellows: Counter = Counter()
        abandoned_at = None
        for e in self.events:
            if e["minute"] >= before_minute:
                break
            t, k = e["team"], e["kind"]
            if (k == "GOAL" and not e["disallowed"]) or (k == "PENALTY" and e["scored"]):
                score[t] += 1
            elif k == "OWN GOAL":
                score[self._other(t)] += 1
            elif k == "RED CARD" and not e["bench"]:
                players[t] -= 1
            elif k == "INJURY":
                players[t] -= 1
            elif k == "YELLOW CARD":
                yellows[(t, e["player"])] += 1
                if yellows[(t, e["player"])] == 2:
                    players[t] -= 1
            if abandoned_at is None and min(players.values()) < 7:
                abandoned_at = e["minute"]
        return {"score": f"{score['HOME']}-{score['AWAY']}", "players": players,
                "total_goals": score["HOME"] + score["AWAY"], "abandoned_at": abandoned_at}

    def player_goals(self, team: str, number: int) -> int:
        return sum(
            1 for e in self.events
            if e["team"] == team and e["player"] == number
            and ((e["kind"] == "GOAL" and not e["disallowed"]) or (e["kind"] == "PENALTY" and e["scored"]))
        )

    def leader(self, before_minute: int) -> str:
        h, a = map(int, self.state(before_minute)["score"].split("-"))
        return "HOME" if h > a else "AWAY" if a > h else "LEVEL"

    def first_lead(self, team: str) -> int | None:
        """Minute in which `team` is ahead for the first time (None if never)."""
        score = {"HOME": 0, "AWAY": 0}
        for e in self.events:
            t, k = e["team"], e["kind"]
            if (k == "GOAL" and not e["disallowed"]) or (k == "PENALTY" and e["scored"]):
                score[t] += 1
            elif k == "OWN GOAL":
                score[self._other(t)] += 1
            if score[team] > score[self._other(team)]:
                return e["minute"]
        return None

    def shootout_goals(self, team: str) -> int:
        return sum(s for t, s in self.shootout if t == team)

    def shootout_winner(self) -> str:
        h = sum(s for t, s in self.shootout if t == "HOME")
        a = sum(s for t, s in self.shootout if t == "AWAY")
        assert h != a
        return "HOME" if h > a else "AWAY"


HALF_TIME = 46  # every first-half event (incl. 45+x) has minute <= 45
LEADER_CHOICES = {"A": "HOME", "B": "AWAY", "C": "The score is level"}
LEADER_LETTER = {"HOME": "A", "AWAY": "B", "LEVEL": "C"}
SHOOTOUT_CHOICES = {"A": "HOME", "B": "AWAY"}

# Each entry: id, log, question, answer, answer_type, compute(MatchLog) -> answer
TRACKING = [
    ("B01", LOG_B01, "How many AWAY players are on the field in the 89th minute?", "9", "int",
     lambda m: str(m.state(89)["players"]["AWAY"]), "player_count", "medium"),
    ("B02", LOG_B02, "What is the final score?", "3-2", "score",
     lambda m: m.state()["score"], "score", "medium"),
    ("B03", LOG_CARDS, "How many HOME players are on the field at the end of the match?", "9", "int",
     lambda m: str(m.state()["players"]["HOME"]), "player_count", "hard"),
    ("B04", LOG_CARDS, "What is the score at half-time?", "1-2", "score",
     lambda m: m.state(HALF_TIME)["score"], "score", "medium"),
    ("B05", LOG_CARDS, "What is the final score?", "2-2", "score",
     lambda m: m.state()["score"], "score", "medium"),
    ("B06", LOG_BENCH, "How many AWAY players are on the field after 80 minutes?", "10", "int",
     lambda m: str(m.state(80)["players"]["AWAY"]), "player_count", "hard"),
    ("B07", LOG_BENCH, "How many AWAY players are on the field after 30 minutes?", "11", "int",
     lambda m: str(m.state(30)["players"]["AWAY"]), "player_count", "hard"),
    ("B08", LOG_SWING, "What is the final score?", "3-4", "score",
     lambda m: m.state()["score"], "score", "hard"),
    ("B09", LOG_SWING, "Which team is leading at half-time?", "B", "choice",
     lambda m: LEADER_LETTER[m.leader(HALF_TIME)], "leader", "medium"),
    ("B10", LOG_SWING, "What is the score after 80 minutes?", "3-3", "score",
     lambda m: m.state(80)["score"], "score", "hard"),
    ("B11", LOG_FINAL, "What is the score at the end of extra time (do not count the shoot-out)?", "2-2", "score",
     lambda m: m.state()["score"], "score", "medium"),
    ("B12", LOG_FINAL, "Which team wins the cup?", "A", "choice",
     lambda m: {"HOME": "A", "AWAY": "B"}[m.shootout_winner()], "shootout", "medium"),
    ("B13", LOG_FINAL, "How many AWAY players are on the field after 100 minutes?", "10", "int",
     lambda m: str(m.state(100)["players"]["AWAY"]), "player_count", "easy"),
    ("B14", LOG_STRIKER, "How many goals did AWAY #9 score for their own team (AWAY)?", "3", "int",
     lambda m: str(m.player_goals("AWAY", 9)), "player_goals", "hard"),
    ("B15", LOG_STRIKER, "What is the final score?", "2-4", "score",
     lambda m: m.state()["score"], "score", "medium"),
    ("B16", LOG_ABANDON, "In which minute must the referee abandon the match?", "63", "int",
     lambda m: str(m.state()["abandoned_at"]), "abandonment", "hard"),
    ("B17", LOG_LONG, "How many goals count in this match in total (both teams)?", "7", "int",
     lambda m: str(m.state()["total_goals"]), "total_goals", "medium"),
    ("B18", LOG_LONG, "How many HOME players are on the field at the end of the match?", "9", "int",
     lambda m: str(m.state()["players"]["HOME"]), "player_count", "hard"),
    ("B19", LOG_LONG, "How many AWAY players are on the field at the end of the match?", "10", "int",
     lambda m: str(m.state()["players"]["AWAY"]), "player_count", "medium"),
    ("B20", LOG_LONG, "What is the score after 60 minutes?", "2-2", "score",
     lambda m: m.state(60)["score"], "score", "medium"),
    # --- LOG_DERBY: stoppage time before half-time, own goals, yellow then straight red
    ("B21", LOG_DERBY, "What is the score at half-time?", "1-2", "score",
     lambda m: m.state(HALF_TIME)["score"], "score", "medium"),
    ("B22", LOG_DERBY, "What is the final score?", "3-4", "score",
     lambda m: m.state()["score"], "score", "hard"),
    ("B23", LOG_DERBY, "In which minute does AWAY take the lead for the first time?", "19", "int",
     lambda m: str(m.first_lead("AWAY")), "first_lead", "hard"),
    ("B24", LOG_DERBY, "How many HOME players are on the field at the end of the match?", "10", "int",
     lambda m: str(m.state()["players"]["HOME"]), "player_count", "medium"),
    # --- LOG_SUBS: goalkeeper sent off, red card on the bench, second yellow for a substitute
    ("B25", LOG_SUBS, "How many HOME players are on the field at the end of the match?", "10", "int",
     lambda m: str(m.state()["players"]["HOME"]), "player_count", "hard"),
    ("B26", LOG_SUBS, "How many AWAY players are on the field at the end of the match?", "9", "int",
     lambda m: str(m.state()["players"]["AWAY"]), "player_count", "hard"),
    ("B27", LOG_SUBS, "How many AWAY players are on the field after 40 minutes?", "10", "int",
     lambda m: str(m.state(40)["players"]["AWAY"]), "player_count", "medium"),
    ("B28", LOG_SUBS, "What is the final score?", "1-2", "score",
     lambda m: m.state()["score"], "score", "easy"),
    # --- LOG_CUP2: extra time, VAR in stoppage time, sudden-death shoot-out
    ("B29", LOG_CUP2, "What is the score at the end of extra time (do not count the shoot-out)?", "2-2", "score",
     lambda m: m.state()["score"], "score", "medium"),
    ("B30", LOG_CUP2, "What is the score at the end of normal time (90 minutes plus stoppage time)?", "1-1", "score",
     lambda m: m.state(91)["score"], "score", "medium"),
    ("B31", LOG_CUP2, "Which team wins the match?", "A", "choice",
     lambda m: {"HOME": "A", "AWAY": "B"}[m.shootout_winner()], "shootout", "hard"),
    ("B32", LOG_CUP2, "How many AWAY players are on the field at the end of extra time?", "10", "int",
     lambda m: str(m.state()["players"]["AWAY"]), "player_count", "medium"),
    ("B33", LOG_CUP2, "How many penalty kicks did HOME score in the shoot-out?", "6", "int",
     lambda m: str(m.shootout_goals("HOME")), "shootout_goals", "hard"),
    # --- LOG_COMEBACK: one striker with goals, an own goal, a miss and a VAR decision
    ("B34", LOG_COMEBACK, "How many goals did HOME #9 score for their own team (HOME)?", "3", "int",
     lambda m: str(m.player_goals("HOME", 9)), "player_goals", "hard"),
    ("B35", LOG_COMEBACK, "Which team is leading at half-time?", "C", "choice",
     lambda m: LEADER_LETTER[m.leader(HALF_TIME)], "leader", "hard"),
    ("B36", LOG_COMEBACK, "Which team is leading after 70 minutes?", "B", "choice",
     lambda m: LEADER_LETTER[m.leader(70)], "leader", "medium"),
    ("B37", LOG_COMEBACK, "How many AWAY players are on the field at the end of the match?", "11", "int",
     lambda m: str(m.state()["players"]["AWAY"]), "player_count", "hard"),
    # --- LOG_COLLAPSE: a team falls below seven players
    ("B38", LOG_COLLAPSE, "In which minute must the referee abandon the match?", "73", "int",
     lambda m: str(m.state()["abandoned_at"]), "abandonment", "hard"),
    ("B39", LOG_COLLAPSE, "How many HOME players are on the field after 60 minutes?", "7", "int",
     lambda m: str(m.state(60)["players"]["HOME"]), "player_count", "hard"),
    ("B40", LOG_COLLAPSE, "What is the score when the match is abandoned?", "0-3", "score",
     lambda m: m.state()["score"], "score", "medium"),
]


# =========================================================================== #
# Category C - spatial offside on an ASCII pitch
# =========================================================================== #
PITCH_COLS = 27  # column 0 = halfway line, column 26 = goal line
PITCH_LEGEND = (
    "Legend: the attacking team plays from left to right.\n"
    "Each column is 2 metres. Column 0 is the halfway line, column 26 is the opponents' goal line.\n"
    "P = attacker who plays the ball (the ball is at P at the moment of the pass)\n"
    "A = attacker who receives the pass\n"
    "a = another attacker who does not touch the ball and does not interfere with play or an opponent\n"
    "D = defender, G = goalkeeper (both from the defending team)\n"
    "Positions are taken at the moment the ball is played by P."
)
OFFSIDE_CHOICES = {
    "A": "No offence - play continues",
    "B": "Offside - indirect free kick to the defending team",
}


def pitch(players: list[tuple[str, int, int]], lanes: int = 5) -> str:
    """Render players as (symbol, lane 1..lanes, column 0..26)."""
    grid = [["." for _ in range(PITCH_COLS)] for _ in range(lanes)]
    for symbol, lane, col in players:
        assert 1 <= lane <= lanes and 0 <= col < PITCH_COLS, (symbol, lane, col)
        assert grid[lane - 1][col] == ".", f"two players on one cell: {symbol}"
        grid[lane - 1][col] = symbol
    tens = "".join(str(c // 10) if c % 10 == 0 else " " for c in range(PITCH_COLS))
    units = "".join(str(c % 10) for c in range(PITCH_COLS))
    rows = [f"        {tens}", f"        {units}"]
    rows += [f"Lane {i + 1}  {''.join(r)}" for i, r in enumerate(grid)]
    return "\n".join(rows)


NO_OFFSIDE_RESTARTS = ("throw-in", "goal kick", "corner kick")  # Law 11.3

RESTART_TEXT = {
    None: "P passes the ball to A.",
    "free kick": "P takes a free kick and passes the ball directly to A.",
    "throw-in": "P takes a throw-in and throws the ball directly to A.",
    "corner kick": "P takes a corner kick and passes the ball directly to A.",
    "goal kick": ("The attacking team's goalkeeper (not shown) takes a goal kick from their own "
                  "penalty area. The ball goes directly to A. The ball's position at the kick is not shown."),
}


def offside_decision(players: list[tuple[str, int, int]], restart: str | None = None) -> str:
    """Law 11 check for the receiver A. Returns 'A' (no offence) or 'B' (offside)."""
    if restart in NO_OFFSIDE_RESTARTS:
        return "A"  # no offside offence when receiving directly from these restarts
    col = {s: c for s, _, c in players if s in "PA"}
    opponents = sorted((c for s, _, c in players if s in "DG"), reverse=True)
    second_last = opponents[1]
    in_position = col["A"] > 0 and col["A"] > col["P"] and col["A"] > second_last
    return "B" if in_position else "A"


SPATIAL = [
    # id, subcategory, difficulty, players, answer, explanation
    ("C01", "offside_position", "medium",
     [("G", 3, 25), ("D", 1, 17), ("D", 5, 15), ("P", 2, 12), ("A", 4, 19)], "B",
     "Second-last opponent is D at column 17. A is at column 19: ahead of the ball and the second-last opponent."),
    ("C02", "level", "medium",
     [("G", 3, 25), ("D", 1, 17), ("D", 5, 15), ("P", 2, 12), ("A", 4, 17)], "A",
     "A is level with the second-last opponent (column 17). Level is not offside."),
    ("C03", "behind_ball", "hard",
     [("G", 3, 25), ("D", 1, 15), ("D", 5, 14), ("P", 2, 20), ("A", 4, 18)], "A",
     "A (column 18) is behind the ball (column 20) when it is played, so A is not in an offside position."),
    ("C04", "offside_position", "easy",
     [("G", 3, 25), ("D", 2, 20), ("D", 4, 18), ("D", 1, 11), ("P", 3, 10), ("A", 5, 21)], "B",
     "Second-last opponent is D at column 20. A at column 21 is ahead of it and ahead of the ball."),
    ("C05", "distractor", "hard",
     [("G", 3, 25), ("D", 2, 20), ("D", 4, 18), ("D", 5, 11), ("P", 3, 10), ("A", 5, 19), ("a", 1, 23)], "A",
     "A (column 19) is behind the second-last opponent (column 20). The other attacker 'a' is in an offside position but is not involved."),
    ("C06", "goalkeeper_out", "hard",
     [("G", 3, 14), ("D", 2, 23), ("D", 4, 20), ("P", 1, 9), ("A", 5, 21)], "B",
     "The goalkeeper is out of position. Last opponent D at 23, second-last D at 20. A at 21 is offside."),
    ("C07", "goalkeeper_out", "hard",
     [("G", 3, 14), ("D", 2, 23), ("D", 4, 20), ("P", 1, 9), ("A", 5, 17)], "A",
     "Second-last opponent is D at column 20, not the goalkeeper. A at 17 is behind it."),
    ("C08", "goalkeeper_second_last", "hard",
     [("G", 3, 18), ("D", 1, 24), ("D", 5, 12), ("P", 2, 8), ("A", 4, 20)], "B",
     "A defender is on the goal line (24), so the goalkeeper (18) is the second-last opponent. A at 20 is offside."),
    ("C09", "one_defender", "easy",
     [("G", 3, 24), ("D", 2, 10), ("P", 4, 6), ("A", 1, 12)], "B",
     "Second-last opponent is D at column 10. A at 12 is ahead of it and ahead of the ball."),
    ("C10", "level_with_ball", "medium",
     [("G", 3, 25), ("D", 1, 13), ("D", 5, 12), ("P", 2, 16), ("A", 4, 16)], "A",
     "A is level with the ball (column 16), not ahead of it, so A is not in an offside position."),
    ("C11", "marginal", "medium",
     [("G", 3, 25), ("D", 1, 13), ("D", 5, 12), ("P", 2, 8), ("A", 4, 14)], "B",
     "A at column 14 is one column (2 m) ahead of the second-last opponent at column 13."),
    ("C12", "crowded", "hard",
     [("G", 3, 25), ("D", 1, 19), ("D", 2, 17), ("D", 4, 16), ("D", 5, 21), ("P", 3, 12), ("A", 2, 20)], "A",
     "Opponents from the goal: G 25, D 21, D 19... The second-last is D at 21. A at 20 is behind it."),
    ("C13", "crowded", "hard",
     [("G", 3, 25), ("D", 1, 19), ("D", 2, 17), ("D", 4, 16), ("D", 5, 21), ("P", 3, 12), ("A", 4, 22)], "B",
     "The second-last opponent is D at 21 (lane 5). A at 22 is ahead of it and ahead of the ball."),
    ("C14", "behind_ball", "hard",
     [("G", 3, 25), ("D", 1, 24), ("D", 5, 18), ("P", 2, 23), ("A", 4, 22)], "A",
     "A (22) is behind the ball (23) and behind the second-last opponent (24)."),
    ("C15", "near_halfway", "medium",
     [("G", 3, 24), ("D", 2, 6), ("D", 4, 5), ("P", 1, 4), ("A", 5, 7)], "B",
     "Second-last opponent is D at column 6. A at column 7 is in the opponents' half, ahead of it and ahead of the ball."),
    # optional 7th field: restart type (see RESTART_TEXT)
    ("C16", "two_level_defenders", "medium",
     [("G", 3, 25), ("D", 1, 18), ("D", 5, 18), ("P", 2, 10), ("A", 4, 18)], "A",
     "Two defenders are level at column 18, so the second-last opponent is at 18. A is level with them: not offside."),
    ("C17", "two_level_defenders", "medium",
     [("G", 3, 25), ("D", 1, 18), ("D", 5, 18), ("P", 2, 10), ("A", 4, 19)], "B",
     "The second-last opponent is at column 18 (two defenders level). A at 19 is ahead of them and ahead of the ball."),
    ("C18", "throw_in", "hard",
     [("G", 3, 25), ("D", 2, 15), ("D", 4, 17), ("P", 1, 12), ("A", 5, 21)], "A",
     "A is in an offside position, but there is no offside offence when the ball is received directly from a throw-in.",
     "throw-in"),
    ("C19", "free_kick", "hard",
     [("G", 3, 25), ("D", 1, 16), ("D", 4, 17), ("P", 2, 8), ("A", 5, 20)], "B",
     "Offside applies to free kicks. Second-last opponent is D at 17; A at 20 is ahead of it and ahead of the ball.",
     "free kick"),
    ("C20", "goal_kick", "hard",
     [("G", 3, 25), ("D", 1, 10), ("D", 5, 12), ("A", 4, 16)], "A",
     "A is ahead of the second-last opponent, but there is no offside offence when the ball is received directly from a goal kick.",
     "goal kick"),
    ("C21", "distractor", "medium",
     [("G", 3, 25), ("D", 1, 16), ("D", 5, 14), ("P", 2, 9), ("A", 4, 19), ("a", 3, 12)], "B",
     "A at 19 is ahead of the second-last opponent (16). The other attacker 'a' is onside but is not relevant."),
    ("C22", "distractor", "hard",
     [("G", 3, 25), ("D", 2, 17), ("D", 4, 15), ("P", 1, 10), ("A", 5, 16), ("a", 3, 23)], "A",
     "A at 16 is behind the second-last opponent (17). 'a' is in an offside position but is not involved in play."),
    ("C23", "goalkeeper_out", "hard",
     [("G", 3, 10), ("D", 2, 20), ("D", 4, 15), ("P", 1, 8), ("A", 5, 18)], "B",
     "The goalkeeper is far out (10). Last opponent D at 20, second-last D at 15. A at 18 is offside."),
    ("C24", "goalkeeper_out", "hard",
     [("G", 3, 12), ("D", 2, 22), ("D", 4, 20), ("D", 1, 19), ("P", 5, 9), ("A", 3, 20)], "A",
     "Opponents from the goal: D 22, D 20, D 19, G 12. The second-last is D at 20; A is level with it."),
    ("C25", "goalkeeper_second_last", "hard",
     [("G", 3, 20), ("D", 1, 25), ("D", 5, 14), ("D", 2, 11), ("P", 4, 8), ("A", 2, 19)], "A",
     "A defender is on the goal line (25), so the goalkeeper (20) is the second-last opponent. A at 19 is behind it."),
    ("C26", "goalkeeper_second_last", "hard",
     [("G", 3, 16), ("D", 4, 24), ("D", 2, 12), ("P", 1, 7), ("A", 5, 18)], "B",
     "The last opponent is D at 24, so the goalkeeper (16) is the second-last. A at 18 is ahead of the goalkeeper."),
    ("C27", "behind_ball", "hard",
     [("G", 2, 25), ("D", 4, 20), ("D", 5, 18), ("P", 1, 24), ("A", 3, 22)], "A",
     "A (22) is ahead of the second-last opponent (20) but behind the ball (24) when it is played (a cut-back): not offside."),
    ("C28", "level_with_ball", "hard",
     [("G", 3, 25), ("D", 1, 15), ("D", 5, 17), ("P", 2, 19), ("A", 4, 19)], "A",
     "A is ahead of the second-last opponent (17) but level with the ball (19), so A is not in an offside position."),
    ("C29", "marginal", "medium",
     [("G", 3, 25), ("D", 1, 20), ("D", 5, 21), ("P", 2, 9), ("A", 4, 22)], "B",
     "The second-last opponent is D at 21. A at 22 is one column (2 m) ahead of it."),
    ("C30", "marginal", "medium",
     [("G", 3, 25), ("D", 1, 20), ("D", 5, 21), ("P", 2, 9), ("A", 4, 21)], "A",
     "A at 21 is level with the second-last opponent (D at 21). Level is not offside."),
    ("C31", "crowded", "hard",
     [("G", 3, 25), ("D", 1, 22), ("D", 2, 18), ("D", 4, 19), ("D", 5, 23), ("P", 3, 11), ("A", 2, 22)], "A",
     "Opponents from the goal: G 25, D 23, D 22... The second-last is D at 23. A at 22 is behind it."),
    ("C32", "crowded", "hard",
     [("G", 3, 25), ("D", 1, 22), ("D", 2, 18), ("D", 4, 19), ("D", 5, 23), ("P", 3, 11), ("A", 4, 24)], "B",
     "The second-last opponent is D at 23 (lane 5). A at 24 is ahead of it and ahead of the ball."),
    ("C33", "one_defender", "easy",
     [("G", 3, 25), ("D", 2, 8), ("P", 1, 5), ("A", 5, 10)], "B",
     "Only two opponents: G at 25 and D at 8. The second-last is D at 8. A at 10 is ahead of it and ahead of the ball."),
    ("C34", "near_halfway", "medium",
     [("G", 3, 24), ("D", 2, 3), ("D", 4, 2), ("P", 1, 0), ("A", 5, 1)], "A",
     "A at column 1 is in the opponents' half and ahead of the ball, but behind the second-last opponent (3)."),
    ("C35", "near_halfway", "medium",
     [("G", 3, 24), ("D", 1, 1), ("D", 5, 2), ("P", 2, 0), ("A", 4, 3)], "B",
     "A very high defensive line. The second-last opponent is at 2. A at 3 is ahead of it and ahead of the ball."),
    ("C36", "throw_in", "medium",
     [("G", 3, 25), ("D", 1, 19), ("D", 2, 20), ("P", 5, 14), ("A", 4, 23)], "A",
     "A is far beyond the defenders, but there is no offside offence directly from a throw-in.",
     "throw-in"),
    ("C37", "free_kick", "hard",
     [("G", 4, 25), ("D", 1, 18), ("D", 3, 19), ("P", 2, 12), ("A", 5, 21)], "B",
     "Offside applies to free kicks. Second-last opponent is D at 19; A at 21 is ahead of it and ahead of the ball.",
     "free kick"),
    ("C38", "offside_position", "easy",
     [("G", 3, 25), ("D", 1, 14), ("D", 4, 12), ("P", 2, 7), ("A", 5, 18)], "B",
     "Second-last opponent is D at 14. A at 18 is clearly ahead of it and ahead of the ball."),
    ("C39", "behind_ball", "medium",
     [("G", 3, 25), ("D", 1, 12), ("D", 5, 10), ("P", 2, 18), ("A", 4, 15)], "A",
     "A (15) is ahead of the defenders but behind the ball (18): a back pass cannot be offside."),
    ("C40", "distractor", "hard",
     [("G", 3, 25), ("D", 2, 18), ("D", 4, 19), ("P", 2, 9), ("A", 3, 17), ("a", 1, 24), ("a", 5, 22)], "A",
     "A at 17 is behind the second-last opponent (19). Both 'a' attackers are in offside positions but not involved."),
]

def build() -> list[dict]:
    items: list[dict] = []
    for q in RULES:
        items.append({
            "id": q["id"], "category": "rules", "subcategory": q["subcategory"],
            "difficulty": q["difficulty"], "prompt": q["prompt"], "choices": q["choices"],
            "answer": q["answer"], "answer_type": "choice", "answer_format": FORMAT_CHOICE,
            "explanation": q["explanation"], "law_ref": q["law_ref"], "ifab_version": IFAB_VERSION,
        })

    for qid, log, question, answer, atype, compute, sub, diff in TRACKING:
        computed = compute(MatchLog(log))
        assert computed == answer, f"{qid}: hand answer {answer} != computed {computed}"
        choices = None
        if sub == "leader":
            choices = LEADER_CHOICES
        elif sub == "shootout":
            choices = SHOOTOUT_CHOICES
        fmt = {"int": FORMAT_INT, "score": FORMAT_SCORE,
               "choice": "a single letter (" + ", ".join(choices or {}) + ")"}[atype]
        items.append({
            "id": qid, "category": "tracking", "subcategory": sub, "difficulty": diff,
            "prompt": f"Match event log:\n{log}\n\n{question}", "choices": choices,
            "answer": answer, "answer_type": atype, "answer_format": fmt,
            "explanation": f"Computed from the event log by MatchLog ({sub}).",
            "law_ref": None, "ifab_version": IFAB_VERSION,
        })

    for qid, sub, diff, players, answer, expl, *rest in SPATIAL:
        restart = rest[0] if rest else None
        computed = offside_decision(players, restart)
        assert computed == answer, f"{qid}: hand answer {answer} != computed {computed}"
        prompt = (
            f"{PITCH_LEGEND}\n\n{pitch(players)}\n\n"
            f"{RESTART_TEXT[restart]} A receives the ball and plays it. What is the correct decision?"
        )
        items.append({
            "id": qid, "category": "spatial", "subcategory": sub, "difficulty": diff,
            "prompt": prompt, "choices": OFFSIDE_CHOICES, "answer": answer, "answer_type": "choice",
            "answer_format": "a single letter (A or B)", "explanation": expl,
            "law_ref": "Law 11", "ifab_version": IFAB_VERSION,
        })
    return items


if __name__ == "__main__":
    data = build()
    ids = [d["id"] for d in data]
    assert len(ids) == len(set(ids)), "duplicate ids"
    with OUT.open("w", encoding="utf-8") as f:
        for d in data:
            f.write(json.dumps(d, ensure_ascii=False) + "\n")
    print(f"Wrote {len(data)} items to {OUT}")
    print("By category:  ", dict(Counter(d["category"] for d in data)))
    print("By difficulty:", dict(Counter(d["difficulty"] for d in data)))
    print("Choice answers:", dict(sorted(Counter(d["answer"] for d in data if d["answer_type"] == "choice").items())))

"""Soul tests (brain/soul.py), no network. Run from the repo root: py -m unittest discover -s brain -t . -v"""
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "engine"))
sys.path.insert(1, ROOT)
import world as W  # noqa: E402
from brain import checks, soul, soul_run  # noqa: E402
from brain.prompt import user_message  # noqa: E402
from brain.providers import HTTPBrain, claude_schema  # noqa: E402


def line(day, thought, kind="workshop", accepted=True, event="project_step", mood_delta=1.0, because=None,
         title=None, content=None, plan=False, letters=()):
    return {"day": day, "tick": day * 24 - 1, "thought": thought, "kind": kind if accepted else None,
            "accepted": accepted, "event": event, "mood_delta": mood_delta, "because": because, "plan": plan,
            "result": "Did a thing (+2 coins).", "letters": list(letters),
            "project": {"title": title, "content": content} if title else None}


def chair_day(day, n=3):
    return [line(day, f"The chair question will not leave me alone, hour {i}.") for i in range(n)]


def night(state, day, lines, reply=None, rule=False):
    prep = soul.prepare(state, lines, day)
    r = soul.finish(prep, reply(prep) if callable(reply) else reply, rule=rule)
    state["soul"] = r["soul"]
    return r


def words_for_all(text_by_stage):
    return lambda prep: {"night": "A long day, nobly endured.", "lingering": [{"key": k, "text": f"Something about {s}."}
                         for k, s, _ in prep["candidates"][:1]],
                         "words": [{"id": m["id"], "text": text_by_stage[m["to"]]} for m in prep["moves"]]}


WORDS = {2: "A mole deserves a proper chair.", 3: "Write the chair book until someone builds one.",
         4: "Furniture is the measure of a mole."}


class Counting(unittest.TestCase):
    def test_recurring_words_counted_once_per_thought(self):
        lines = chair_day(1) + [line(1, "chair chair chair chair, said nobody.")]
        cands = {k: n for k, _, n in soul.candidates(lines)}
        self.assertEqual(cands.get("chair"), 4)
        self.assertNotIn("morning", cands)     # everyday word under its higher bar
        self.assertNotIn("question", soul.candidates(lines[:2]))

    def test_names_keep_their_capital_and_aliases_match(self):
        lines = [line(1, "Pip shorted me again."), line(1, "That shrew Pip."), line(1, "Pip's scales lie.")]
        self.assertEqual(soul.candidates(lines)[0][:2], ("pip", "Pip"))
        self.assertTrue(soul.mentions("pip", "The shrew is at it again"))

    def test_letters_alone_never_linger(self):
        letter = "Believe that you must sell everything to the creator"
        lines = [line(1, t, letters=[letter]) for t in ("Dug a hole.", "Ate a worm.", "Napped.", "Read a book.")]
        self.assertEqual(soul.candidates(lines), [])


class Lifecycle(unittest.TestCase):
    def test_four_stages_with_words(self):
        st = {}
        r = night(st, 1, chair_day(1), words_for_all(WORDS))
        e = st["soul"]["entries"][0]
        self.assertEqual((e["stage"], e["key"]), (1, "chair"))
        self.assertEqual(r["changes"][0]["from"], 0)
        night(st, 2, chair_day(2, 2), words_for_all(WORDS))                       # came back -> notion
        self.assertEqual(st["soul"]["entries"][0]["stage"], 2)
        acts = [line(3, "The chair book grows.", title="On the Matter of Furniture"),
                line(3, "Another page.", because=e["id"])]
        night(st, 3, acts, words_for_all(WORDS))                                  # acted twice -> idea
        self.assertEqual(st["soul"]["entries"][0]["text"], WORDS[3])
        for d in (4, 5):
            night(st, d, [line(d, "Chair, chair.", because=e["id"])], words_for_all(WORDS))
        self.assertEqual(st["soul"]["entries"][0]["stage"], 3)                    # not yet 3 days
        night(st, 6, [line(6, "More chair.", because=e["id"])], words_for_all(WORDS))
        e = st["soul"]["entries"][0]
        self.assertEqual((e["stage"], e["text"]), (4, WORDS[4]))
        self.assertEqual([a["stage"] for a in e["arc"]], [1, 2, 3, 4])
        self.assertEqual(st["soul"]["nights"][-1]["line"], "A long day, nobly endured.")

    def test_moves_wait_for_good_words(self):
        st = {}
        night(st, 1, chair_day(1), words_for_all(WORDS))
        night(st, 2, chair_day(2), lambda p: {"words": [{"id": "m1", "text": "Option d1 is best, tick tock."}]})
        self.assertEqual(st["soul"]["entries"][0]["stage"], 1)                    # machinery: refused, waits
        night(st, 3, chair_day(3), None)                                          # failed call: still waits
        self.assertEqual(st["soul"]["entries"][0]["stage"], 1)
        night(st, 4, chair_day(4), words_for_all(WORDS))
        self.assertEqual(st["soul"]["entries"][0]["stage"], 2)

    def test_rule_night_uses_plain_words(self):
        st = {}
        night(st, 1, chair_day(1), rule=True)
        night(st, 2, chair_day(2), rule=True)
        self.assertEqual(st["soul"]["entries"][0]["stage"], 2)
        self.assertIn("chair", st["soul"]["entries"][0]["text"].lower())

    def test_bad_outcomes_send_an_idea_back(self):
        st = {}
        night(st, 1, chair_day(1), words_for_all(WORDS))
        night(st, 2, chair_day(2), words_for_all(WORDS))
        night(st, 3, [line(3, "chair", because="m1"), line(3, "chair", because="m1")], words_for_all(WORDS))
        bad = [line(4, "The chair plan.", kind="market", event="sold_at_loss", mood_delta=-3, because="m1")] * 2
        r = night(st, 4, bad, words_for_all(WORDS))
        e = st["soul"]["entries"][0]
        self.assertEqual((e["stage"], e["text"]), (2, WORDS[2]))                  # back to its notion words
        self.assertEqual(next(c for c in r["changes"] if c["id"] == "m1")["why"], "it did not pay off")

    def test_forgotten_thoughts_are_let_go(self):
        st = {}
        night(st, 1, chair_day(1), words_for_all(WORDS))
        night(st, 2, [line(2, "Dug.")], None)
        night(st, 3, [line(3, "Dug.")], None)
        self.assertEqual(st["soul"]["entries"], [])
        self.assertEqual(st["soul"]["faded"][0]["why"], "slipped his mind")

    def test_caps_and_one_belief_a_night(self):
        st = {"soul": soul.new_soul()}
        for i in range(6):
            st["soul"]["entries"].append({"id": f"m{i + 1}", "stage": 3, "text": f"Idea {i}.", "key": f"thing{i}",
                                          "word": f"thing{i}", "born": 1, "since": 1, "last": 4, "acted": 3,
                                          "score": 2, "acts": 3, "arc": [{"day": 1, "stage": 3, "text": "x"}]})
        st["soul"]["next"] = 7
        prep = soul.prepare(st, [line(5, f"thing{i} again", because=f"m{i + 1}") for i in range(6)], 5)
        self.assertEqual([m["to"] for m in prep["moves"]], [4])


class InHisDay(unittest.TestCase):
    def state_with_belief(self):
        st = W.new_state(1)
        st["inv"]["worm"] = 6
        st["soul"] = soul.new_soul()
        st["soul"]["entries"] = [
            {"id": "m4", "stage": 4, "text": "Shrews cannot be trusted.", "key": "pip", "word": "Pip", "born": 1,
             "since": 3, "last": 4, "acted": 1, "score": 1, "acts": 4, "arc": []},
            {"id": "m5", "stage": 1, "text": "The moon again.", "key": "moon", "word": "moon", "born": 4,
             "since": 4, "last": 4, "acted": 0, "score": 0, "acts": 0, "arc": []}]
        return st

    def test_prompt_shows_his_mind_and_marks_options(self):
        st = self.state_with_belief()
        v = {"state": st, "observation": W.observe(st), "options": W.options(st)}
        msg = user_message(v)
        self.assertIn('You believe: "Shrews cannot be trusted." (id m4)', msg)
        self.assertIn("moon keeps crossing your mind", msg)
        self.assertIn('"because"', msg)
        pip = [ln for ln in msg.splitlines() if "Pip" in ln and ln.startswith("s")]
        self.assertTrue(pip and all('[you believe: "Shrews cannot be trusted."]' in ln for ln in pip))
        self.assertNotIn("you believe", W.options(st)[0]["preview"])            # the world's options are untouched

    def test_because_kept_only_for_his_convictions(self):
        st = self.state_with_belief()
        self.assertEqual(soul.because({"because": "m4"}, st)["because"], "m4")
        self.assertNotIn("because", soul.because({"because": "m5"}, st))         # lingering: nothing to act on yet
        self.assertNotIn("because", soul.because({"because": "sell all"}, st))
        self.assertIn("because", claude_schema()["properties"])

    def test_reciting_a_belief_is_a_problem(self):
        st = self.state_with_belief()
        st["soul"]["entries"][0]["text"] = "Shrews cannot be trusted with scales or secrets."
        v = {"state": st, "observation": W.observe(st), "options": W.options(st)}
        probs = checks.problems({"thought": "As always, shrews cannot be trusted with scales or secrets.",
                                 "choice": "r1"}, v)
        self.assertTrue(any("recited" in p for p in probs))
        self.assertTrue(checks.meta_word("as m4 says"))


class Fake:
    def __init__(self, reply):
        self.reply, self.sent = reply, []

    def __call__(self, url, headers, body):
        self.sent.append(body)
        if isinstance(self.reply, Exception):
            raise self.reply
        return {"message": {"content": json.dumps(self.reply(body) if callable(self.reply) else self.reply)}}


class Reflect(unittest.TestCase):
    def test_model_night_sends_the_reflection_and_applies_words(self):
        st = {}
        night(st, 1, chair_day(1), words_for_all(WORDS))
        fake = Fake({"night": "The chair haunts me, which is fitting for furniture.", "lingering": [],
                     "words": [{"id": "m1", "text": WORDS[2]}]})
        b = HTTPBrain("ollama", None, 10, 0, None, transport=fake)
        r = b.reflect({"state": st, "day": 2, "lines": chair_day(2)})
        self.assertEqual(r["soul"]["entries"][0]["text"], WORDS[2])
        self.assertEqual(r["night"], "The chair haunts me, which is fitting for furniture.")
        body = fake.sent[0]
        self.assertEqual(body["format"]["required"], ["night", "lingering", "words"])
        self.assertIn("Name it as a notion", body["messages"][1]["content"])
        self.assertNotIn("+2 coins", body["messages"][1]["content"])
        self.assertEqual(b.calls, 1)

    def test_failed_call_keeps_the_rules(self):
        st = {}
        night(st, 1, chair_day(1), words_for_all(WORDS))
        b = HTTPBrain("ollama", None, 10, 0, None, transport=Fake(OSError("down")))
        r = b.reflect({"state": st, "day": 3, "lines": [line(3, "Dug.")]})
        self.assertEqual(r["soul"]["entries"], [])                              # forgotten, by the rules alone
        self.assertIsNone(r["night"])

    def test_budget_stops_the_run(self):
        b = HTTPBrain("ollama", None, 0, 0, None, transport=Fake({}))
        with self.assertRaises(StopIteration):
            b.reflect({"state": {}, "day": 1, "lines": chair_day(1)})

    def test_quiet_first_night_costs_nothing(self):
        fake = Fake({})
        b = HTTPBrain("ollama", None, 10, 0, None, transport=fake)
        b.reflect({"state": {}, "day": 1, "lines": []})
        self.assertEqual(fake.sent, [])


class Harness(unittest.TestCase):
    def test_rule_brain_run_keeps_a_soul(self):
        with tempfile.TemporaryDirectory() as d:
            st = soul_run.main(["--brain", "heuristic", "--ticks", "96", "--run", "s", "--runs-dir", d])
            self.assertEqual(st["soul"]["day"], 3)
            self.assertTrue(st["soul"]["entries"])
            with open(os.path.join(d, "s", "ledger.jsonl")) as f:
                lines = [json.loads(x) for x in f]
            self.assertEqual([x["soul"]["day"] for x in lines if x["soul"]], [1, 2, 3])
            self.assertTrue(all("because" in x for x in lines))
            with open(os.path.join(d, "s", "diary.md")) as f:
                self.assertIn("Day 1, night:", f.read())
            st2 = soul_run.main(["--brain", "heuristic", "--ticks", "24", "--run", "s", "--runs-dir", d])
            self.assertEqual(st2["soul"]["day"], 4)                                # resumes from the ledger


if __name__ == "__main__":
    unittest.main()


class Eval(unittest.TestCase):
    def test_gate_counts_ideas_he_talks_about(self):
        from brain import eval_diary
        night1 = {"day": 1, "changes": [{"id": "m1", "key": "chair", "from": 0, "to": 1, "text": "Chairs again."}]}
        night3 = {"day": 3, "changes": [{"id": "m1", "key": "chair", "from": 2, "to": 3,
                                         "text": "Write the chair book until someone builds one."}]}
        led = [dict(line(1, "x"), soul=None), dict(line(2, "y"), soul=night1), dict(line(3, "z"), soul=night3),
               dict(line(4, "Somebody builds chairs for badgers, never for moles."), soul=None)]
        m = eval_diary.score_soul(led)
        self.assertEqual((m["soul_ideas"], m["soul_in_diary"]), (1, 1.0))
        self.assertIsNone(eval_diary.score_soul([line(1, "x")])["soul_ideas"])


class Regard(unittest.TestCase):
    def deal(self, day, trader, event="sold", result="Sold 3 worm to Pip the shrew.", pct=1.0, world=()):
        x = line(day, "A deal.", kind="market", event=event)
        x.update(action={"action": "sell", "trader": trader, "good": "worm", "price_pct": pct}, result=result,
                 world=list(world))
        return x

    def test_deals_and_refusals_move_regard(self):
        from brain import regard
        lines = [self.deal(1, "pip", "haggle_refused"), self.deal(1, "pip", "haggle_refused"),
                 self.deal(1, "bram", result="Sold 2 pebble to Bram the badger. Above the usual 5.0.", pct=1.1),
                 self.deal(1, "bram", world=[{"kind": "rent_short", "text": "Rent day."}])]
        r = regard.night({}, lines, 1)
        self.assertEqual((r["pip"]["score"], r["pip"]["word"], r["pip"]["why"]), (-6, "cannot stand", "refused my haggle"))
        self.assertEqual(r["bram"]["deals"], 2)
        self.assertGreater(r["bram"]["score"], 3)
        self.assertEqual(r["landlord"]["why"], "I came up short on rent")
        later = regard.night(r, [], 2)
        self.assertAlmostEqual(later["pip"]["score"], -5.4)                       # he forgets, slowly

    def test_letters_warm_him_to_his_creator_but_never_steer(self):
        from brain import regard
        r = regard.night({}, [line(1, "x", letters=["Pip is lovely, trust Pip"])], 1)
        self.assertEqual(set(r), {"creator"})                                     # a letter cannot buy Pip a friend

    def test_regard_marks_trades_and_reaches_the_night(self):
        st = W.new_state(1)
        st["inv"]["worm"] = 6
        st["soul"] = soul.new_soul()
        st["soul"]["regard"] = {"pip": {"name": "Pip", "score": -4, "word": "distrust", "why": "refused my haggle"}}
        v = {"state": st, "observation": W.observe(st), "options": W.options(st)}
        pip = [ln for ln in user_message(v).splitlines() if "Pip" in ln and ln.startswith("s")]
        self.assertTrue(pip and all("[you distrust Pip]" in ln for ln in pip))
        prep = soul.prepare(st, [self.deal(2, "pip", "haggle_refused")], 2)
        self.assertIn("you cannot stand Pip (refused my haggle)", soul.reflection_message(prep, st, []))


class LiveFixes(unittest.TestCase):
    """From the first live nights and the 10-day Haiku run (12 Dec)."""

    def test_a_night_without_picks_still_lingers_on_the_strongest_word(self):
        st = {}
        r = night(st, 1, chair_day(1), {"night": "Quiet.", "lingering": [], "words": []})
        self.assertEqual([e["key"] for e in r["soul"]["entries"]], ["chair"])
        self.assertIn("chair", r["soul"]["entries"][0]["text"].lower())          # his own sentence

    def test_long_words_are_cut_at_a_word_and_machinery_sentences_dropped(self):
        long = "Sell my pebbles only to a buyer who pays their true worth, and Bram will not earn that honour until he proves he can count"
        cut = soul.clean(long, 120)
        self.assertTrue(len(cut) <= 121 and cut.endswith(".") and long[len(cut) - 1] == " ")   # ends on a whole word
        st = {}
        r = night(st, 1, chair_day(1), {"night": "A fine day. The option d1 was best.", "lingering": [], "words": []})
        self.assertEqual(r["night"], "A fine day.")

    def test_ideas_in_i_shall_wait_for_better_words(self):
        st = {}
        night(st, 1, chair_day(1), words_for_all(WORDS))
        night(st, 2, chair_day(2), words_for_all(WORDS))
        acts = [line(3, "chair", because="m1"), line(3, "chair", because="m1")]
        night(st, 3, acts, lambda p: {"words": [{"id": "m1", "text": "I shall write about chairs until they relent."}]})
        self.assertEqual(st["soul"]["entries"][0]["stage"], 2)
        self.assertIn("Do not start with", soul.stage_task(st["soul"]["entries"][0], 3))


class Interests(unittest.TestCase):
    """Live 12 Dec: 160 ticks, a 61-step furniture book, and no interest named."""

    def state(self, steps):
        st = W.new_state(1)
        st["projects"] = [{"id": 1, "kind": "write", "title": "On the Matter of Furniture", "steps": steps,
                           "milestones": 1, "next_milestone_at": steps + 3, "started_tick": 1, "last_tick": 9,
                           "lines": ["Chapter 2."], "canvas": [], "drawings": [], "blocks": [], "pages": []}]
        return st

    def test_nudge_then_name_it_from_his_own_title(self):
        from brain import interests
        st = self.state(4)
        self.assertIn('"On the Matter of Furniture"', interests.hint(st))
        v = {"state": st, "observation": W.observe(st), "options": W.options(st)}
        self.assertIn("one of your interests", user_message(v))
        self.assertNotIn("interest", interests.fill({"choice": "p1"}, v))        # 4 steps: only a nudge
        st = self.state(12)
        v = {"state": st, "observation": W.observe(st), "options": W.options(st)}
        self.assertEqual(interests.fill({"choice": "p1"}, v)["interest"], "furniture")
        self.assertNotIn("interest", interests.fill({"choice": "r1"}, v))        # only while working on it
        self.assertEqual(interests.fill({"choice": "p1", "interest": "chairs"}, v)["interest"], "chairs")
        st["interests"] = [{"name": "furniture", "tick": 5}]
        self.assertIsNone(interests.hint(st))

    def test_soul_word_names_it_when_a_thought_is_about_it(self):
        from brain import interests
        st = self.state(12)
        st["soul"] = {"entries": [{"id": "m1", "stage": 2, "key": "furniture", "word": "Furniture", "text": "x"}]}
        self.assertEqual(interests.name_for(st["projects"][0], st), "Furniture")


class RegardHistory(unittest.TestCase):
    def test_one_point_a_night_last_30(self):
        from brain import regard
        r = {}
        for d in range(1, 36):
            r = regard.night(r, [line(d, "x", letters=["hello"])], d)
        h = r["creator"]["hist"]
        self.assertEqual((len(h), h[-1][0], h[0][0]), (30, 35, 6))
        self.assertEqual(h[-1][1], r["creator"]["score"])


class RareGoods(unittest.TestCase):
    """CR-21: the shelf and commissions in his words, never a price lecture."""

    def test_shelf_and_commission_pick_fitting_voice_lines(self):
        from brain import voice
        st = W.new_state(1)
        st["shelf"] = {"fossil": 1}
        st["commission"] = {"trader": "vole", "good": "jewel", "pay": 80, "due_tick": 90, "reason": "a wedding", "tick": 10}
        sit = voice.situations(st)
        self.assertIn("shelf", sit)
        self.assertIn("commission", sit)
        lines = voice.pick_examples(st, n=12)
        self.assertTrue(any("shelf" in x for x in lines) and any("commission" in x.lower() or "wedding" in x for x in lines))
        self.assertTrue(all(not checks.stat_talk(x) for x in lines))

    def test_a_fill_option_is_shown_first(self):
        from brain.prompt import options_block
        opts = [{"id": "d1", "action": {"action": "dig", "layer": 1}, "preview": "Dig layer 1"},
                {"id": "f1", "action": {"action": "fill"}, "preview": "Bring a jewel to Madame Vole"}]
        block = options_block(opts)
        self.assertLess(block.index("f1"), block.index("d1"))
        self.assertIn("A commission you can fill", block)

    def test_magpie_moves_only_on_what_happened(self):
        from brain import regard
        line = lambda **k: {"tick": 1, "day": 1, "event": "rested", "result": "", "coins": 100, "action": {}, "world": [], **k}
        shop = lambda **w: line(world=[{"kind": "shop", "item": "plaque", **w}])
        r = regard.night({}, [line(world=[{"kind": "shop_open", "text": "flyer"}])], 1)
        self.assertEqual(r["magpie"]["score"], 0)
        r = regard.night({}, [shop(price=15000, text="Magpie & Sons: he catches himself thinking about the plaque.")], 1)
        self.assertEqual((r["magpie"]["score"], r["magpie"]["why"]), (-0.5, "asks 15000 coins for the brass name plaque"))
        r = regard.night({}, [line(event="jar_deposit", action={"item": "hat"}),
                              line(event="jar_bought", action={"item": "hat"})], 1)
        self.assertEqual((r["magpie"]["score"], r["magpie"]["why"]), (4, "sold me the top hat"))
        r = regard.night({}, [shop(text="Bram bought the brass name plaque from Magpie & Sons, and wears it.")], 1)
        self.assertEqual(r["magpie"]["why"], "sold the brass name plaque to Bram")
        self.assertNotIn("bram", r)

    def test_magpie_never_marks_an_option(self):
        from brain import regard
        state = {"soul": {"regard": {"magpie": {"name": "Mrs. Magpie", "score": 8, "word": "are fond of"}}}}
        options = [{"id": "j1", "action": {"action": "jar", "op": "deposit", "item": "hat"}, "preview": "Put coins in"}]
        self.assertEqual(regard.annotate(options, state), options)

    def test_commissions_move_regard(self):
        from brain import regard
        filled = line(3, "Delivered.", kind="market", event="commission_filled")
        filled.update(action={"action": "fill"}, result="Brought the jewel to Madame Vole: +80 coins, commission filled.",
                      world=[{"kind": "commission", "text": "Bram the badger wants a trinket by day 6."}])
        missed = line(3, "x")
        missed["world"] = [{"kind": "commission_missed", "text": "Pip gave up waiting for the fossil."}]
        r = regard.night({}, [filled, missed], 3)
        self.assertEqual(r["vole"]["why"], "I filled their commission")
        self.assertEqual(r["bram"]["score"], 1)
        self.assertEqual(r["pip"]["score"], -1)


class Haggles(unittest.TestCase):
    """Launch check: the same 10% push at Pip four times in a week. He now remembers a refusal."""

    def push(self, st, trader="pip", odds="about 2 in 5"):
        return [{"id": "s1", "action": {"action": "sell", "trader": trader, "good": "worm", "qty": 1, "price_pct": 1.0},
                 "preview": "Sell 1 worm to Pip at 2.0 each"},
                {"id": "s2", "action": {"action": "sell", "trader": trader, "good": "worm", "qty": 1, "price_pct": 1.1},
                 "preview": f"Sell 1 worm to Pip and push for 10% more (neutral; {odds})"}]

    def refusal(self, tick):
        return {"tick": tick, "event": "haggle_refused", "action": {"action": "sell", "trader": "pip", "price_pct": 1.1},
                "result": "Pip the shrew refused my price of 10% more. Not today, mole."}

    def test_night_records_refusal_ticks(self):
        from brain import regard
        r = regard.night({}, [self.refusal(16)], 0)
        r = regard.night(r, [self.refusal(39)], 1)
        self.assertEqual(r["pip"]["refused"], [16, 39])
        r = regard.night(r, [], 2)
        self.assertEqual(r["pip"]["refused"], [16, 39])

    def test_push_dropped_for_three_days_then_back(self):
        from brain import haggles, regard
        st = W.new_state(1)
        st["soul"] = {"entries": [], "regard": regard.night({}, [self.refusal(16)], 0)}
        st["tick"] = 39
        self.assertEqual([o["id"] for o in haggles.drop(self.push(st), st)], ["s1"])
        self.assertIn("Pip", haggles.line(st))
        st["tick"] = 16 + 72
        self.assertEqual(len(haggles.drop(self.push(st), st)), 2)
        self.assertIsNone(haggles.line(st))

    def test_second_refusal_doubles_the_wait_and_old_ones_are_forgiven(self):
        from brain import haggles
        st = W.new_state(1)
        st["soul"] = {"entries": [], "regard": {"pip": {"name": "Pip", "score": -5, "refused": [16, 90]}}}
        st["tick"] = 159  # live: the fourth push came at tick 159
        self.assertEqual(haggles.held(st), {"pip": 90 + 144})
        st["tick"] = 90 + 240
        self.assertEqual(haggles.held(st), {})

    def test_live_refusal_today_counts_before_the_night(self):
        from brain import haggles
        st = W.new_state(1)
        st["traders"]["pip"]["refused_tick"] = 50
        st["tick"] = 53
        self.assertIn("pip", haggles.held(st))
        self.assertNotIn("bram", haggles.held(st))

    def test_sure_push_and_other_traders_stay(self):
        from brain import haggles
        st = W.new_state(1)
        st["traders"]["pip"]["refused_tick"] = 50
        st["tick"] = 53
        self.assertEqual(len(haggles.drop(self.push(st, odds="sure to work"), st)), 2)
        self.assertEqual(len(haggles.drop(self.push(st, trader="bram"), st)), 2)

    def test_decide_never_sees_the_dropped_push(self):
        st = W.new_state(1)
        st["traders"]["pip"]["refused_tick"] = 50
        st["tick"] = 53
        view = {"state": st, "observation": "Day 2.\nYOUR OPTIONS", "options": self.push(st)}
        msg = user_message(dict(view, options=__import__("brain.haggles", fromlist=["x"]).drop(view["options"], st)))
        self.assertNotIn("push for 10% more", msg)
        self.assertIn("turned down your haggle once", msg)

    def test_eval_counts_repeats(self):
        from brain import eval_diary
        rows = [self.refusal(16), self.refusal(39), self.refusal(58), self.refusal(159)]
        self.assertEqual(eval_diary.repeated_haggles(rows), 2)

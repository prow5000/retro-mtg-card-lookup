#!/usr/bin/env python3
"""Unit tests for the Kaypro + Raspberry Pi Zero MTG lookup tool."""

from __future__ import annotations

import importlib.machinery
import importlib.util
import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

SCRIPT_PATH = Path(__file__).resolve().parent.parent / "mtg"


def load_mtg_module():
    loader = importlib.machinery.SourceFileLoader("mtg_mod", str(SCRIPT_PATH))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


mtg = load_mtg_module()


LIGHTNING_BOLT = {
    "id": "bolt-001",
    "name": "Lightning Bolt",
    "mana_cost": "{R}",
    "type_line": "Instant",
    "oracle_text": "Lightning Bolt deals 3 damage to any target.",
    "flavor_text": "The sparkmage shrieked, calling on the rage of the storms of his youth.",
    "set": "lea",
    "set_name": "Limited Edition Alpha",
    "collector_number": "161",
    "rarity": "common",
    "artist": "Christopher Rush",
    "released_at": "1993-08-05",
    "prices": {"usd": "0.50", "usd_foil": "2.00", "eur": "0.40", "tix": "0.05"},
    "legalities": {
        "standard": "not_legal",
        "pioneer": "not_legal",
        "modern": "legal",
        "legacy": "legal",
        "vintage": "legal",
        "commander": "legal",
        "pauper": "legal",
    },
    "colors": ["R"],
    "color_identity": ["R"],
    "cmc": 1.0,
    "edhrec_rank": 64,
    "image_uris": {"art_crop": "https://cards.scryfall.io/art_crop/bolt.jpg"},
    "rulings_uri": "https://api.scryfall.com/cards/bolt-001/rulings",
}

DELVER_DFC = {
    "id": "delver-001",
    "name": "Delver of Secrets // Insectile Aberration",
    "set": "isd",
    "set_name": "Innistrad",
    "collector_number": "51",
    "rarity": "common",
    "artist": "Nils Hamm",
    "released_at": "2011-09-30",
    "prices": {"usd": "1.10"},
    "legalities": {"legacy": "legal", "pauper": "legal"},
    "card_faces": [
        {
            "name": "Delver of Secrets",
            "mana_cost": "{U}",
            "type_line": "Creature — Human Wizard",
            "oracle_text": "At the beginning of your upkeep, you may look at the top card of your library. If it’s an instant or sorcery card, you may reveal it and transform Delver of Secrets.",
            "power": "1",
            "toughness": "1",
            "image_uris": {"art_crop": "https://cards.scryfall.io/art_crop/delver_front.jpg"},
        },
        {
            "name": "Insectile Aberration",
            "mana_cost": "",
            "type_line": "Creature — Human Insect",
            "oracle_text": "Flying",
            "power": "3",
            "toughness": "2",
            "image_uris": {"art_crop": "https://cards.scryfall.io/art_crop/delver_back.jpg"},
        },
    ],
}

BONECRUSHER_ADVENTURE = {
    "id": "bcg-001",
    "name": "Bonecrusher Giant // Stomp",
    "set": "eld",
    "set_name": "Throne of Eldraine",
    "collector_number": "115",
    "rarity": "rare",
    "artist": "Victor Adame Minguez",
    "released_at": "2019-10-04",
    "prices": {"usd": "0.75"},
    "image_uris": {"art_crop": "https://cards.scryfall.io/art_crop/bcg.jpg"},
    "card_faces": [
        {
            "name": "Bonecrusher Giant",
            "mana_cost": "{2}{R}",
            "type_line": "Creature — Giant",
            "oracle_text": "Whenever Bonecrusher Giant becomes the target of a spell, Bonecrusher Giant deals 2 damage to that spell's controller.",
            "power": "4",
            "toughness": "3",
        },
        {
            "name": "Stomp",
            "mana_cost": "{1}{R}",
            "type_line": "Instant — Adventure",
            "oracle_text": "Damage can't be prevented this turn. Stomp deals 2 damage to any target.",
        },
    ],
}

LONG_PLANESWALKER = {
    "id": "pw-001",
    "name": "Jace, the Mind Sculptor",
    "mana_cost": "{2}{U}{U}",
    "type_line": "Legendary Planeswalker — Jace",
    "oracle_text": (
        "+2: Look at the top card of target player's library. You may put that card on the bottom of that player's library.\n"
        "0: Draw three cards, then put two cards from your hand on top of your library in any order.\n"
        "\u22121: Return target creature to its owner's hand.\n"
        "\u221212: Exile all cards from target player's library, then that player shuffles their hand into their library."
    ),
    "flavor_text": "His mind was a labyrinth of mirrors, each reflecting a different future that he alone could command and reshape at will.",
    "loyalty": "3",
    "set": "wwk",
    "set_name": "Worldwake",
    "collector_number": "31",
    "rarity": "mythic",
    "artist": "Jason Chan",
    "released_at": "2010-02-05",
    "prices": {"usd": "20.00"},
    "image_uris": {"art_crop": "https://cards.scryfall.io/art_crop/jace.jpg"},
}


class TestAsciiAndTerminal(unittest.TestCase):
    def test_to_ascii_transliterates_mtg_symbols(self):
        src = "Creature \u2014 Elf\n\u2022 \u22122: \u201cS\u00e9ance\u201d & \u00c6ther\u2026 \u00bd\x07\x1b"
        out = mtg.to_ascii(src)
        self.assertTrue(out.isascii())
        self.assertIn("Creature - Elf", out)
        self.assertIn("* -2:", out)
        self.assertIn('"Seance" & AEther... 1/2', out)
        self.assertNotIn("\x07", out)
        self.assertNotIn("\x1b", out)

    def test_clear_sequences(self):
        self.assertEqual(mtg.clear_sequence("kaypro"), "\x1a")
        self.assertEqual(mtg.clear_sequence("ansi"), "\x1b[2J\x1b[H")
        self.assertEqual(mtg.clear_sequence("plain"), "")

    def test_kaypro_clear_delay_sleeps_after_ctrl_z(self):
        buf = io.StringIO()
        with mock.patch.object(mtg, "_drain_stdout") as drain_mock, \
             mock.patch.object(mtg.time, "sleep") as sleep_mock:
            with redirect_stdout(buf):
                mtg.write_screen(["hello"], "kaypro", 79, clear_delay=0.25)
        drain_mock.assert_called_once()
        sleep_mock.assert_called_once_with(0.25)
        self.assertEqual(buf.getvalue(), "\x1ahello\n")

        buf2 = io.StringIO()
        with mock.patch.object(mtg, "_drain_stdout") as drain_mock2, \
             mock.patch.object(mtg.time, "sleep") as sleep_mock2:
            with redirect_stdout(buf2):
                mtg.write_screen(["hello"], "ansi", 79, clear_delay=0.25)
        drain_mock2.assert_not_called()
        sleep_mock2.assert_not_called()

    def test_pad_art_strips_ansi_and_enforces_dimensions(self):
        raw = ["\x1b[32m###\x1b[0m\u2588\u2588", "abc"]
        padded = mtg.pad_art(raw, 10, 4)
        self.assertEqual(len(padded), 4)
        for line in padded:
            self.assertEqual(len(line), 10)
            self.assertTrue(line.isascii())
        self.assertTrue(padded[0].startswith("###"))


class TestCardLayoutAndPagination(unittest.TestCase):
    def test_kaypro_79_col_width_and_no_trailing_spaces(self):
        art = mtg.placeholder_art(38, 19, "ART")
        frame, cur_p, tot_p = mtg.compose_frame(
            card=LIGHTNING_BOLT,
            face_idx=0,
            view="card",
            page=1,
            art_lines=art,
            rulings=[],
            cols=79,
            content_rows=21,
            show_art=True,
        )
        self.assertEqual(len(frame), 21)
        self.assertEqual((cur_p, tot_p), (1, 1))
        for line in frame:
            self.assertLessEqual(len(line), 79, f"Line exceeded 79 cols: {line!r}")
            self.assertEqual(line, line.rstrip(), f"Trailing whitespace wastes baud: {line!r}")
            self.assertTrue(line.isascii())
        joined = "\n".join(frame)
        self.assertIn("Lightning Bolt", joined)
        self.assertIn("{R}", joined)
        self.assertIn("LEA #161 [C]", joined)

    def test_long_card_pins_loyalty_and_paginates(self):
        pane1, cur1, tot = mtg.build_card_pane(LONG_PLANESWALKER, 0, width=38, height=21, page=1)
        self.assertGreater(tot, 1)
        self.assertEqual(cur1, 1)
        self.assertEqual(len(pane1), 21)
        # Loyalty must be visible on page 1 (never pushed off screen!)
        self.assertIn("Loyalty: 3", pane1[-1])
        self.assertIn(f"Pg 1/{tot}", pane1[-1])

        pane2, cur2, _ = mtg.build_card_pane(LONG_PLANESWALKER, 0, width=38, height=21, page=2)
        self.assertEqual(cur2, 2)
        self.assertIn("Loyalty: 3", pane2[-1])
        self.assertIn(f"Pg 2/{tot}", pane2[-1])
        self.assertIn("reshape at will", "\n".join(pane2))
        self.assertIn("-12:", "\n".join(pane1 + pane2))

    def test_double_faced_card_has_two_flippable_faces(self):
        faces = mtg.extract_faces(DELVER_DFC)
        self.assertEqual(len(faces), 2)
        front_pane, _, _ = mtg.build_card_pane(DELVER_DFC, 0, width=38, height=21, page=1)
        back_pane, _, _ = mtg.build_card_pane(DELVER_DFC, 1, width=38, height=21, page=1)
        self.assertIn("Delver of Secrets", "\n".join(front_pane))
        self.assertIn("1/1", front_pane[-1])
        self.assertIn("[1/2]", front_pane[-1])
        self.assertIn("Insectile Aberration", "\n".join(back_pane))
        self.assertIn("3/2", back_pane[-1])
        self.assertIn("[2/2]", back_pane[-1])

    def test_adventure_card_combines_both_halves(self):
        faces = mtg.extract_faces(BONECRUSHER_ADVENTURE)
        self.assertEqual(len(faces), 1)
        pane, _, _ = mtg.build_card_pane(BONECRUSHER_ADVENTURE, 0, width=38, height=21, page=1)
        text = "\n".join(pane)
        self.assertIn("Bonecrusher Giant", text)
        self.assertIn("// Stomp {1}{R}", text)
        self.assertIn("4/3", pane[-1])

    def test_rulings_and_legal_views(self):
        rulings = [
            {"published_at": "2004-10-04", "comment": "Can target any creature, player, or planeswalker."}
        ]
        r_pane, _, _ = mtg.build_rulings_pane(LIGHTNING_BOLT, rulings, width=38, height=21, page=1)
        self.assertIn("2004-10-04:", "\n".join(r_pane))

        l_pane, _, _ = mtg.build_legal_pane(LIGHTNING_BOLT, width=38, height=21, page=1)
        l_text = "\n".join(l_pane)
        self.assertIn("Mod : LEGAL", l_text)
        self.assertIn("Std : --", l_text)
        self.assertIn("$0.50", l_text)

    def test_no_art_full_width_mode(self):
        frame, _, _ = mtg.compose_frame(
            card=LIGHTNING_BOLT,
            face_idx=0,
            view="card",
            page=1,
            art_lines=None,
            rulings=[],
            cols=79,
            content_rows=21,
            show_art=False,
        )
        self.assertEqual(len(frame), 21)
        for line in frame:
            self.assertLessEqual(len(line), 79)
        self.assertNotIn(" | Lightning", "\n".join(frame))


class TestPillowRenderer(unittest.TestCase):
    def test_pil_renderer_produces_exact_7bit_ascii_grid(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Pillow not installed")

        img = Image.new("RGB", (64, 48))
        for y in range(48):
            for x in range(64):
                v = int((x / 63.0) * 255)
                img.putpixel((x, y), (v, v, v))
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        png_bytes = buf.getvalue()

        normal = mtg.render_art_pil(png_bytes, 38, 19, invert=False)
        inverted = mtg.render_art_pil(png_bytes, 38, 19, invert=True)
        self.assertIsNotNone(normal)
        self.assertIsNotNone(inverted)
        self.assertEqual(len(normal), 19)
        self.assertEqual(len(normal[0]), 38)
        self.assertTrue(all(line.isascii() for line in normal))
        # Left side dark -> space, right side bright -> '@' (reversed when inverted)
        self.assertEqual(normal[0][0], " ")
        self.assertEqual(normal[0][-1], "@")
        self.assertEqual(inverted[0][0], "@")
        self.assertEqual(inverted[0][-1], " ")


class TestCacheAndOfflineFallback(unittest.TestCase):
    def test_cache_roundtrip_and_offline_search(self):
        with tempfile.TemporaryDirectory() as tmp:
            cache = mtg.CardCache(root=Path(tmp))
            cache.put_card(LIGHTNING_BOLT, query="bolt")
            cache.put_card(DELVER_DFC, query="delver")
            cache.put_rulings("bolt-001", [{"published_at": "2020-01-01", "comment": "Zap."}])
            cache.put_art("https://example/art.jpg", "pil", 38, 19, False, ["#" * 38] * 19)

            self.assertEqual(cache.get_card_by_query("BOLT")["id"], "bolt-001")
            self.assertEqual(cache.get_card_by_query("insectile aberration")["id"], "delver-001")
            self.assertEqual(len(cache.get_rulings("bolt-001")), 1)
            art = cache.get_art("https://example/art.jpg", "pil", 38, 19, False)
            self.assertEqual(art[0], "#" * 38)

            found = cache.search_offline("lightning")
            self.assertEqual([c["id"] for c in found], ["bolt-001"])

            st = cache.stats()
            self.assertEqual(st["cards"], 2)
            self.assertEqual(st["art"], 1)
            self.assertEqual(st["rulings"], 1)

            cache.clear()
            self.assertEqual(cache.stats()["cards"], 0)

    def test_network_error_falls_back_to_stale_cache(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = {"KAYPRO_MTG_CACHE": tmp}
            with mock.patch.dict(os.environ, env):
                cache = mtg.CardCache()
                cache.put_card(LIGHTNING_BOLT, query="bolt")

                args = mtg.build_parser().parse_args(["--term", "plain", "--no-art", "--refresh", "bolt"])
                app = mtg.MTGApp(args)
                with mock.patch.object(
                    app.client,
                    "named_fuzzy",
                    side_effect=mtg.ScryfallError("offline", network=True),
                ):
                    card, cands = app.lookup_card("bolt")
                self.assertEqual(card["id"], "bolt-001")
                self.assertEqual(cands, [])
                self.assertIn("OFFLINE", app.status_note)


class TestEmblemAndBadges(unittest.TestCase):
    def test_all_mono_artifact_colorless_land_and_multicolor_emblems(self):
        samples = [
            {"name": "Swords", "colors": ["W"], "color_identity": ["W"], "type_line": "Instant", "cmc": 1, "edhrec_rank": 3},
            {"name": "Counterspell", "colors": ["U"], "color_identity": ["U"], "type_line": "Instant", "cmc": 2, "edhrec_rank": 25},
            {"name": "Diabolic Intent", "colors": ["B"], "color_identity": ["B"], "type_line": "Sorcery", "cmc": 2, "edhrec_rank": 342},
            {"name": "Lightning Bolt", "colors": ["R"], "color_identity": ["R"], "type_line": "Instant", "cmc": 1, "edhrec_rank": 64},
            {"name": "Llanowar Elves", "colors": ["G"], "color_identity": ["G"], "type_line": "Creature - Elf", "cmc": 1, "edhrec_rank": 120},
            {"name": "Sol Ring", "colors": [], "color_identity": [], "type_line": "Artifact", "cmc": 1, "edhrec_rank": 1},
            {"name": "Kozilek", "colors": [], "color_identity": [], "type_line": "Legendary Creature - Eldrazi", "cmc": 10, "edhrec_rank": 800},
            {"name": "Command Tower", "colors": [], "color_identity": [], "type_line": "Land", "cmc": 0, "edhrec_rank": 2},
            {"name": "Breeding Pool", "colors": [], "color_identity": ["U", "G"], "type_line": "Land - Forest Island", "cmc": 0, "edhrec_rank": 80},
            {"name": "Niv-Mizzet", "colors": ["U", "R"], "color_identity": ["U", "R"], "type_line": "Legendary Creature - Dragon", "cmc": 6, "edhrec_rank": 400},
            {"name": "Atraxa", "colors": ["W", "U", "B", "G"], "color_identity": ["W", "U", "B", "G"], "type_line": "Legendary Creature - Phyrexian Angel", "cmc": 4, "edhrec_rank": 900},
            {"name": "Ur-Dragon", "colors": ["W", "U", "B", "R", "G"], "color_identity": ["W", "U", "B", "R", "G"], "type_line": "Legendary Creature - Dragon Avatar", "cmc": 9, "edhrec_rank": 700},
        ]
        for card in samples:
            frame, _, _ = mtg.compose_frame(
                card=card, face_idx=0, view="card", page=1,
                art_lines=None, rulings=[], cols=79, content_rows=21, style="emblem",
            )
            self.assertEqual(len(frame), 21, f"Bad height for {card['name']}")
            for ln in frame:
                self.assertLessEqual(len(ln), 79, f"Exceeded 79 cols for {card['name']}: {ln!r}")
                self.assertEqual(ln, ln.rstrip())
                self.assertTrue(ln.isascii())

    def test_prestige_and_commander_badges(self):
        gc = {"name": "Rhystic Study", "game_changer": True, "edhrec_rank": 12}
        self.assertIn("GAME CHANGER", "\n".join(mtg.build_badge_box(gc, 38)))

        staple = {"name": "Diabolic Intent", "edhrec_rank": 342}
        self.assertIn("COMMANDER STAPLE", "\n".join(mtg.build_badge_box(staple, 38)))

        top100 = {"name": "Sol Ring", "edhrec_rank": 1}
        self.assertIn("EDH TOP 100", "\n".join(mtg.build_badge_box(top100, 38)))

        res = {"name": "Gaea's Cradle", "reserved": True, "edhrec_rank": 210}
        self.assertIn("RESERVED STAPLE", "\n".join(mtg.build_badge_box(res, 38)))

        banned = {"name": "Black Lotus", "reserved": True, "legalities": {"commander": "banned"}}
        self.assertIn("BANNED IN EDH", "\n".join(mtg.build_badge_box(banned, 38)))

        niv = {"name": "Niv-Mizzet", "colors": ["U", "R"], "color_identity": ["U", "R"], "type_line": "Legendary Creature - Dragon", "cmc": 6}
        panel = "\n".join(mtg.build_emblem_panel(niv, 0, 38, 21))
        self.assertIn("IZZET", panel)
        self.assertIn("[U]", panel)
        self.assertIn("[R]", panel)
        self.assertIn("[CMDR]", panel)


class TestCLIEndToEnd(unittest.TestCase):
    def test_oneshot_cli_and_ambiguous_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.dict(os.environ, {"KAYPRO_MTG_CACHE": tmp}):
                buf = io.StringIO()
                with mock.patch.object(mtg.ScryfallClient, "named_fuzzy", return_value=LIGHTNING_BOLT):
                    with redirect_stdout(buf):
                        rc = mtg.main(["--term", "kaypro", "--clear-delay", "0", "bolt"])
                self.assertEqual(rc, 0)
                out = buf.getvalue()
                self.assertTrue(out.startswith("\x1a"))
                self.assertIn("Lightning Bolt", out)
                self.assertIn("EDH TOP 100", out)

                # Ambiguous fuzzy error -> auto-fallback to search list (exit code 2)
                buf2 = io.StringIO()
                ambig_err = mtg.ScryfallError("Too many cards", status=404, error_type="ambiguous")
                with mock.patch.object(mtg.ScryfallClient, "named_fuzzy", side_effect=ambig_err), \
                     mock.patch.object(mtg.ScryfallClient, "search_cards", return_value={"data": [LIGHTNING_BOLT, DELVER_DFC], "total_cards": 2}):
                    with redirect_stdout(buf2):
                        rc2 = mtg.main(["--term", "plain", "--no-cache", "l"])
                self.assertEqual(rc2, 2)
                self.assertIn("AMBIGUOUS:", buf2.getvalue())
                self.assertIn("Lightning Bolt", buf2.getvalue())

    def test_interactive_mode_key_navigation(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.dict(os.environ, {"KAYPRO_MTG_CACHE": tmp}):
                args = mtg.build_parser().parse_args(["--term", "plain", "--no-art"])
                app = mtg.MTGApp(args)
                # Flip DFC -> Legalities -> Rulings -> Card -> Quit
                keys = iter(["f", "l", "u", "c", "q"])
                buf = io.StringIO()
                with mock.patch.object(app, "_read_key", side_effect=lambda: next(keys)), \
                     mock.patch.object(app.client, "fetch_rulings", return_value=[]):
                    with redirect_stdout(buf):
                        rc = app.run_interactive(initial_card=DELVER_DFC)
                self.assertEqual(rc, 0)
                out = buf.getvalue()
                self.assertIn("Delver of Secrets", out)
                self.assertIn("Insectile Aberration", out)
                self.assertIn("DETAILS:", out)
                self.assertIn("RULINGS:", out)

    def test_junk_drawer_menu_and_welcome_navigation(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.dict(os.environ, {"KAYPRO_MTG_CACHE": tmp}):
                args = mtg.build_parser().parse_args(["--term", "plain"])
                app = mtg.MTGApp(args)
                # Open [=] drawer -> close with [=] -> open with m -> jump to Welcome with w -> Quit
                keys = iter(["=", "=", "m", "w", "q"])
                buf = io.StringIO()
                with mock.patch.object(app, "_read_key", side_effect=lambda: next(keys)):
                    with redirect_stdout(buf):
                        rc = app.run_interactive(initial_card=LIGHTNING_BOLT)
                self.assertEqual(rc, 0)
                out = buf.getvalue()
                self.assertIn("[===] MENU / JUNK DRAWER", out)
                self.assertIn("[=]Menu", out)
                self.assertIn("[=]Close", out)
                self.assertIn("KAYPRO MTG CARD LOOKUP", out)

    def test_party_mode_loops_until_keypress(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.dict(os.environ, {"KAYPRO_MTG_CACHE": tmp}):
                cards = iter([LIGHTNING_BOLT, DELVER_DFC, BONECRUSHER_ADVENTURE])
                # 1st card: timeout (None) -> 2nd card: Space skip (" ") -> 3rd card: stop key ("x")
                waits = iter([None, " ", "x"])
                buf = io.StringIO()
                with mock.patch.object(mtg.ScryfallClient, "random_card", side_effect=lambda q=None: next(cards)), \
                     mock.patch.object(mtg.MTGApp, "_read_key_timeout", side_effect=lambda t: next(waits)):
                    with redirect_stdout(buf):
                        rc = mtg.main(["--term", "plain", "--party", "--party-delay", "1"])
                self.assertEqual(rc, 0)
                out = buf.getvalue()
                self.assertIn("PARTY MODE", out)
                self.assertIn("Lightning Bolt", out)
                self.assertIn("Delver of Secrets", out)
                self.assertIn("Bonecrusher Giant", out)

    def test_party_mode_from_interactive_lands_on_last_card(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.dict(os.environ, {"KAYPRO_MTG_CACHE": tmp}):
                args = mtg.build_parser().parse_args(["--term", "plain"])
                app = mtg.MTGApp(args)
                # Start on welcome -> press '!' for Party -> stop on 2nd card -> quit interactive
                cards = iter([LIGHTNING_BOLT, DELVER_DFC])
                waits = iter([None, "k"])
                keys = iter(["!", "q"])
                buf = io.StringIO()
                with mock.patch.object(app.client, "random_card", side_effect=lambda q=None: next(cards)), \
                     mock.patch.object(app, "_read_key_timeout", side_effect=lambda t: next(waits)), \
                     mock.patch.object(app, "_read_key", side_effect=lambda: next(keys)):
                    with redirect_stdout(buf):
                        rc = app.run_interactive()
                self.assertEqual(rc, 0)
                out = buf.getvalue()
                self.assertIn("Party stopped", out)
                self.assertIn("Delver of Secrets", out)


if __name__ == "__main__":
    unittest.main()

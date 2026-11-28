import copy
import hashlib
import unittest
from tools.validate_eis_actor_details import validate_actor_details


class ActorDetailsValidationTests(unittest.TestCase):
    def setUp(self):
        self.original = '<section id="secret-test" class="secret"><p>@UUID[Actor.target]{Target} [[/r 1d10]]</p></section>'
        self.actors = [{"_id": "actor", "name": "Source", "system": {"details": {"gmnotes": {"value": self.original}}}}]
        self.draft = {"entries": {"actor": {"sourceName": "Source", "fields": {"gmnotes": {"sourceSha256": hashlib.sha256(self.original.encode()).hexdigest(), "value": self.original.replace("Target", "Цель")}}}}}

    def report(self):
        return validate_actor_details(self.actors, self.draft)

    def test_display_label_can_change(self):
        self.assertEqual(self.report()["errors"], [])

    def test_target_uuid_cannot_change(self):
        v = self.draft["entries"]["actor"]["fields"]["gmnotes"]
        v["value"] = v["value"].replace("Actor.target", "Actor.wrong")
        self.assertTrue(any("commands" in e for e in self.report()["errors"]))

    def test_secret_identity_cannot_change(self):
        v = self.draft["entries"]["actor"]["fields"]["gmnotes"]
        v["value"] = v["value"].replace("secret-test", "secret-other")
        self.assertTrue(any("secret" in e for e in self.report()["errors"]))

    def test_mechanical_details_cannot_be_emitted(self):
        fields = self.draft["entries"]["actor"]["fields"]
        fields["status"] = copy.deepcopy(fields["gmnotes"])
        self.assertTrue(any("forbidden details field" in e for e in self.report()["errors"]))

    def test_dice_expression_cannot_change(self):
        v = self.draft["entries"]["actor"]["fields"]["gmnotes"]
        v["value"] = v["value"].replace("1d10", "1d100")
        self.assertTrue(any("rolls" in e for e in self.report()["errors"]))

    def test_source_edit_invalidates_translation_binding(self):
        self.actors[0]["system"]["details"]["gmnotes"]["value"] += '<p>New source</p>'
        self.assertTrue(any("hash" in e for e in self.report()["errors"]))

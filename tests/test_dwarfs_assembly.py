import importlib.util
from pathlib import Path
import unittest
spec=importlib.util.spec_from_file_location("assemble_dwarfs",Path(__file__).resolve().parents[1]/"tools/assemble_dwarfs.py")
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
class DwarfAssemblyTests(unittest.TestCase):
 def test_translated_heading_keeps_source_slug(self):
  self.assertEqual(module.heading_ids("<h4>Bugman’s Rangers</h4>","<h4>Странники Багмана</h4>"),'<h4 id="bugmans-rangers">Странники Багмана</h4>')
 def test_existing_anchor_not_replaced(self):
  self.assertEqual(module.heading_ids('<h2 id="fixed">English</h2>','<h2 id="fixed">Русский</h2>'),'<h2 id="fixed">Русский</h2>')
 def test_only_confirmed_broken_anchors_are_repaired(self):
  prefix="Compendium.wfrp4e-dwarfs.journals.JournalEntry.UkIU8sCEdw5FxjQv.JournalEntryPage."
  self.assertEqual(module.repair_links(prefix+"SGKS71f2hhCeZdEP#keep-watch"),prefix+"gaDSo4gERjuVRLof")
  self.assertEqual(module.repair_links("Compendium.foreign.journals.JournalEntry.id#keep-watch"),"Compendium.foreign.journals.JournalEntry.id#keep-watch")
if __name__=="__main__":unittest.main()

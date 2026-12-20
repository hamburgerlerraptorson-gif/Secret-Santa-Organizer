import tempfile, unittest
from pathlib import Path
from types import SimpleNamespace
from src.core.assignment import Participant, participants_from_docs, draw, AssignmentError
from src.core.documents import load, DocumentError
from src.core.export import create_draw

class CoreTests(unittest.TestCase):
 def test_derangement(self):
  p=[Participant(x,x) for x in 'ABCD']; m,_=draw(p,set(),b'k'*32)
  self.assertEqual(set(m),set('ABCD')); self.assertEqual(set(m.values()),set('ABCD'))
  self.assertTrue(all(a!=b for a,b in m.items()))
 def test_one_way_and_mutual(self):
  docs=[SimpleNamespace(name=x,text=x) for x in 'ABC']
  p=participants_from_docs(docs,[('A','B',False),('B','C',True)]); d={x.name:x for x in p}
  self.assertIn('B',d['A'].cannot_receive); self.assertNotIn('A',d['B'].cannot_receive)
  self.assertIn('C',d['B'].cannot_receive); self.assertIn('B',d['C'].cannot_receive)
 def test_two_person_repeat_impossible(self):
  p=[Participant('A','a'),Participant('B','b')]; _,fp=draw(p,set(),b'k'*32)
  with self.assertRaises(AssignmentError): draw(p,{fp},b'k'*32)
 def test_duplicate_names(self):
  with self.assertRaises(AssignmentError): draw([Participant('A',''),Participant('a','')],set(),b'k'*32)
 def test_txt_preserves_newlines_and_filename(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'Alice.txt'; p.write_bytes(b'hello\r\nideas\r\n'); doc=load(p)
   self.assertEqual(doc.name,'Alice'); self.assertEqual(doc.text,'hello\r\nideas\r\n')
 def test_empty_txt_rejected(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'Blank.txt'; p.write_text('')
   with self.assertRaises(DocumentError): load(p)
 def test_export_names_only(self):
  with tempfile.TemporaryDirectory() as d:
   docs=[SimpleNamespace(name='Alice',text='A'),SimpleNamespace(name='Bob',text='B')]
   dest,fp=create_draw(docs,[],Path(d)/'out',set(),b'k'*32)
   self.assertEqual({p.name for p in dest.iterdir()},{'for Alice.txt','for Bob.txt'})


 def test_markdown_import_converts_formatting_and_escaped_newlines(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'Notes.md'; p.write_text('# Gift ideas\\n\\n- **Books**\\n- *Tea*\\n',encoding='utf-8')
   doc=load(p)
   self.assertIn('Gift ideas',doc.text)
   self.assertIn('• Books',doc.text)
   self.assertIn('• Tea',doc.text)
   self.assertNotIn('**',doc.text)
   self.assertNotIn('\\n',doc.text)

 def test_multiline_txt_preserves_literal_backslash_n(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'Example.txt'; p.write_text('First line\nSecond line\\n literal',encoding='utf-8')
   doc=load(p)
   self.assertIn('\\n literal',doc.text)

 def test_odt_import_extracts_paragraphs_and_table(self):
  import zipfile
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'Ideas.odt'
   content='''<?xml version="1.0" encoding="UTF-8"?>
   <office:document-content
    xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0"
    xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0"
    xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0">
    <office:body><office:text>
     <text:h>Gift ideas</text:h><text:p>Books and tea</text:p>
     <table:table><table:table-row>
      <table:table-cell><text:p>Blue</text:p></table:table-cell>
      <table:table-cell><text:p>Green</text:p></table:table-cell>
     </table:table-row></table:table>
    </office:text></office:body></office:document-content>'''
   with zipfile.ZipFile(p,'w') as zf: zf.writestr('content.xml',content)
   doc=load(p)
   self.assertIn('Gift ideas',doc.text)
   self.assertIn('Books and tea',doc.text)
   self.assertIn('Blue\tGreen',doc.text)
   self.assertNotIn('\\n', doc.text)
   self.assertNotIn('\\t', doc.text)
   self.assertNotIn('\\n', doc.text)
   self.assertNotIn('\\t', doc.text)
   self.assertNotIn('\\n', doc.text)
   self.assertNotIn('\\t', doc.text)

if __name__=='__main__': unittest.main()

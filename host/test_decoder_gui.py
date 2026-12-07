import unittest
import tkinter as tk
from decoder_gui import DecoderPanel
from test_protocol_core import segments,serial,spiwave,i2cwave

class PanelTests(unittest.TestCase):
    def setUp(self):
        try:self.root=tk.Tk()
        except tk.TclError as exc:self.skipTest(str(exc))
        self.root.withdraw()
    def tearDown(self):
        if hasattr(self,'root'):self.root.destroy()
    def test_uart(self):
        p=DecoderPanel(self.root,segments(serial([0x55])));p.baud.set('500');p.decode();self.root.update()
        self.assertIn('"byte": 85',p.output.get('1.0','end'))
        p.baud.set('9600');p.decode();self.assertIn('ERROR',p.output.get('1.0','end'))
    def test_spi(self):
        p=DecoderPanel(self.root,segments(spiwave(0xA5)),language='EN');p.kind.set('SPI');p.duplex.set(True);p.decode();self.root.update()
        self.assertIn('"mosi": [165]',p.output.get('1.0','end'));self.assertIn('"miso": [105]',p.output.get('1.0','end'))
    def test_i2c(self):
        p=DecoderPanel(self.root,segments(i2cwave([(0xA0,True)])));p.kind.set('I2C');p.decode();self.root.update()
        self.assertIn('"address": 80',p.output.get('1.0','end'))
if __name__=='__main__':unittest.main()

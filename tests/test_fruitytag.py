"""
Tests unitaires pour FruityTag FindMy
"""
import unittest
import base64
import server

class TestFruityTag(unittest.TestCase):
    def test_key_generation(self):
        keys = server.generate_findmy_keys()
        self.assertIn("public_key_b64", keys)
        self.assertIn("private_key_b64", keys)
        self.assertIn("ble_advertisement_hex", keys)
        
        # Vérification du décodage base64
        pub_bytes = base64.b64decode(keys["public_key_b64"])
        priv_bytes = base64.b64decode(keys["private_key_b64"])
        self.assertEqual(len(pub_bytes), 28)
        self.assertEqual(len(priv_bytes), 32)
        
        # Vérification de l'entête Apple BLE (0x4C 0x00 0x12 0x19 0x10)
        self.assertTrue(keys["ble_advertisement_hex"].startswith("4C 00 12 19 10"))

    def test_serial_command_key_set(self):
        dummy_key = "dGVzdF9rZXlfZm9yX2ZpbmRteV9ub2RlXzEyMzQ1Ng=="
        resp = server.handle_serial_command("tag-nrf52-01", f"findmy key set {dummy_key}")
        self.assertIn("[OK]", resp)
        self.assertIn(dummy_key[:12], resp)
        
        # Vérification lecture
        resp_get = server.handle_serial_command("tag-nrf52-01", "findmy key get")
        self.assertIn(dummy_key, resp_get)

    def test_serial_command_status(self):
        resp = server.handle_serial_command("tag-nrf52-01", "findmy status")
        self.assertIn("SuperMini nRF52840", resp)
        self.assertIn("Advertising", resp)
        self.assertIn("Battery", resp)

    def test_serial_command_battery(self):
        resp = server.handle_serial_command("tag-nrf52-01", "findmy battery")
        self.assertIn("mV", resp)
        self.assertIn("%", resp)

    def test_serial_command_reboot(self):
        resp = server.handle_serial_command("tag-nrf52-01", "findmy reboot")
        self.assertIn("Soft device reset initiated", resp)

    def test_tags_data_integrity(self):
        self.assertGreaterEqual(len(server.TAGS), 2)
        tag = server.TAGS[0]
        self.assertIn("current_lat", tag)
        self.assertIn("current_lon", tag)
        self.assertIn("accuracy_m", tag)
        self.assertIn("soc", tag)

if __name__ == "__main__":
    unittest.main()

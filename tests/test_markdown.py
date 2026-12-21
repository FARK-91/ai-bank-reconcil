import unittest

from src.markdown import txt_to_markdown


class TestTxtToMarkdown(unittest.TestCase):
    def test_convierte_txt_a_markdown(self):
        txt_content = "2026-12-18|REF001|ABONO CLIENTE|1500.00\r\n2026-12-18|REF002|COMISION|-25.50\r\n"

        result = txt_to_markdown(txt_content)

        expected = (
            "# Estado de cuenta\n\n"
            "```text\n"
            "2026-12-18|REF001|ABONO CLIENTE|1500.00\n"
            "2026-12-18|REF002|COMISION|-25.50\n"
            "```"
        )
        self.assertEqual(result, expected)


if __name__ == "__main__":
    unittest.main()

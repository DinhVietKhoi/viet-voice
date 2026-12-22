import unittest

from viet_voice.reading_rules import apply_reading_rules, read_integer


class ReadingRulesTests(unittest.TestCase):
    def assert_reading(self, cases):
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(apply_reading_rules(text), (expected, []))

    def test_integers(self):
        cases = {0: "không", 10: "mười", 15: "mười lăm", 21: "hai mươi mốt", 24: "hai mươi bốn", 55: "năm mươi lăm",
                 101: "một trăm linh một", 110: "một trăm mười", 1005: "một nghìn không trăm linh năm",
                 2026: "hai nghìn không trăm hai mươi sáu", 1000000: "một triệu",
                 1002003: "một triệu không trăm linh hai nghìn không trăm linh ba", 2000000000: "hai tỷ"}
        for number, expected in cases.items():
            with self.subTest(number=number):
                self.assertEqual(read_integer(number), expected)

    def test_dates_and_times(self):
        self.assert_reading({
            "Lúc 8h30 ngày 21/03/2026.": "Lúc tám giờ ba mươi ngày hai mươi mốt tháng ba năm hai nghìn không trăm hai mươi sáu.",
            "Hẹn 5/4/2026": "Hẹn ngày mùng năm tháng tư năm hai nghìn không trăm hai mươi sáu",
            "sáng 2/9, trời nắng": "sáng mùng hai tháng chín, trời nắng",
            "tháng 12/2025": "tháng mười hai năm hai nghìn không trăm hai mươi lăm",
            "20h, 14:05": "hai mươi giờ, mười bốn giờ năm",
        })

    def test_numbers_money_and_units(self):
        self.assert_reading({
            "Giá 125.000 đồng, giảm 15%.": "Giá một trăm hai mươi lăm nghìn đồng, giảm mười lăm phần trăm.",
            "3,2 tỷ và 3,05": "ba phẩy hai tỷ và ba phẩy không năm",
            "37,5°C; -5 °C; 20 độ C": "ba mươi bảy phẩy năm độ xê; âm năm độ xê; hai mươi độ xê",
            "45m2, 80 km/h, 2,8 km": "bốn mươi lăm mét vuông, tám mươi ki lô mét trên giờ, hai phẩy tám ki lô mét",
            "1,2,3": "một, hai, ba",
            "Có 7-9 giờ": "Có bảy đến chín giờ",
            "thắng 2-1": "thắng hai một",
            "Năm 1975.": "Năm một nghìn chín trăm bảy mươi lăm.",
        })

    def test_codes_phone_and_roman(self):
        self.assert_reading({
            "Gọi 0912345678.": "Gọi không chín một hai ba bốn năm sáu bảy tám.",
            "Gọi 0912 345 678": "Gọi không chín một hai ba bốn năm sáu bảy tám",
            "Gọi 0912-345-678": "Gọi không chín một hai ba bốn năm sáu bảy tám",
            "Gọi +84 912 345 678": "Gọi không chín một hai ba bốn năm sáu bảy tám",
            "phòng 1505": "phòng một năm không năm",
            "thế kỷ XIX, chương IV": "thế kỷ mười chín, chương bốn",
        })

    def test_abbreviations(self):
        self.assert_reading({
            "UBND TP.HCM họp.": "Ủy ban nhân dân Thành phố Hồ Chí Minh họp.",
            "GS.TS Nguyễn An": "giáo sư tiến sĩ Nguyễn An",
            "TP. Huế": "thành phố Huế",
        })

    def test_context_decides_reading(self):
        self.assert_reading({
            "Việt Nam thua Nhật Bản 1-2.": "Việt Nam thua Nhật Bản một hai.",
            "Đội thắng 2-3 trận": "Đội thắng hai đến ba trận",
            "Bật điều hòa 25-27 độ C cho mát.": "Bật điều hòa hai mươi lăm đến hai mươi bảy độ xê cho mát.",
            "Công ty thua lỗ 10-15% mỗi quý.": "Công ty thua lỗ mười đến mười lăm phần trăm mỗi quý.",
            "hòa tan 2-3 thìa đường": "hòa tan hai đến ba thìa đường",
            "thắng thầu 3-5 dự án": "thắng thầu ba đến năm dự án",
            "Tối 7-9h, 7h30-9h": "Tối bảy đến chín giờ, bảy giờ ba mươi đến chín giờ",
            "Thắng 0-3 trước Lào": "Thắng không ba trước Lào",
            "Tỷ số 1-3 nghiêng về Lào": "Tỷ số một ba nghiêng về Lào",
            "Thời kỳ hòa bình 14-19.": "Thời kỳ hòa bình mười bốn đến mười chín.",
            "Cộng hòa (1955-1975)": "Cộng hòa (một nghìn chín trăm năm mươi lăm đến một nghìn chín trăm bảy mươi lăm)",
            "Ngủ mỗi ngày 7-8 tiếng.": "Ngủ mỗi ngày bảy đến tám tiếng.",
            "Tỷ số 21:19": "Tỷ số hai mươi mốt mười chín",
            "Thua 0-3.": "Thua không ba.",
            "Uống ngày 2-3 lần sau ăn.": "Uống ngày hai đến ba lần sau ăn.",
            "Sáng 7-9 giờ": "Sáng bảy đến chín giờ",
            "Chương XL.": "Chương bốn mươi.",
            "Pha loãng 1:10.": "Pha loãng một trên mười.",
            "Gọi 1800 599 920.": "Gọi một tám không không năm chín chín chín hai không.",
            "Pha theo tỉ lệ 1:10.": "Pha theo tỉ lệ một trên mười.",
            "-500g thịt": "- năm trăm gam thịt",
            "Nhiệt độ -3 độ.": "Nhiệt độ âm ba độ.",
            "TP. Đà Nẵng, BS Đặng Thị B": "thành phố Đà Nẵng, bác sĩ Đặng Thị B",
            "CHƯƠNG II": "CHƯƠNG hai",
            "Phần C": "Phần C",
            "Thế kỷ XX và XXI": "Thế kỷ hai mươi và hai mươi mốt",
            "Hotline 1900 1234.": "Hotline một chín không không một hai ba bốn.",
            "Đếm 1,2,3.": "Đếm một, hai, ba.",
            "Ngày 05 tháng 08": "Ngày mùng năm tháng tám",
            "từ ngày 2-9 tháng 5": "từ ngày hai đến chín tháng năm",
        })

    def test_ambiguous_readings_are_reported(self):
        cases = {
            "Ngày 2-9, cả nước treo cờ.": "Ngày mùng hai tháng chín, cả nước treo cờ.",
            "Giá 1,000,000đ.": "Giá một triệu đồng.",
            "Chị Trần Thị Q. Theo lời kể": "Chị Trần Thị Q. Theo lời kể",
            "ở Q. Đống Đa": "ở quận Đống Đa",
            "Sáng 1-5, người dân đổ về trung tâm.": "Sáng mùng một tháng năm, người dân đổ về trung tâm.",
            "Số 12 Lê Lợi, P. Bến Thành, Q. Tân Bình.": "Số mười hai Lê Lợi, phường Bến Thành, quận Tân Bình.",
            "Bệnh nhân P. Hiện sức khỏe ổn định.": "Bệnh nhân P. Hiện sức khỏe ổn định.",
            "chiến thắng 30-4.": "chiến thắng ba mươi bốn.",
            "Lớp 9H": "Lớp 9H",
            "giá 1,000 đồng": "giá một phẩy không không không đồng",
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                spoken, warnings = apply_reading_rules(text)
                self.assertEqual(spoken, expected)
                self.assertTrue(warnings)

    def test_very_long_number_is_read_by_digit(self):
        self.assertEqual(len(apply_reading_rules("1" * 5000)[0].split()), 5000)

    def test_plain_text_and_pause_markers_are_unchanged(self):
        self.assert_reading({
            "Đêm ấy, bà bảo: Vào đi con… Ngoài ấy lạnh!": "Đêm ấy, bà bảo: Vào đi con… Ngoài ấy lạnh!",
            "TRUYỆN MA LÀNG QUÊ": "TRUYỆN MA LÀNG QUÊ",
            "Nghỉ[pause=1.5s]rồi đi": "Nghỉ[pause=1.5s]rồi đi",
        })

    def test_ambiguous_or_unknown_tokens_warn(self):
        for text in ("còn 3/4 bình", "mã A12B", "tổ chức XKZT", "xem 9-3"):
            with self.subTest(text=text):
                self.assertTrue(apply_reading_rules(text)[1])


if __name__ == "__main__":
    unittest.main()

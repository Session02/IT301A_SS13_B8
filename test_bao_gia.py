from bao_gia import PricingService, QuoteCache


def make():
    service = PricingService()
    return service, QuoteCache(service)


def test_cung_quang_duong_hai_loai_xe():
    service, cache = make()
    assert cache.quote(5.2, "Bike") == 35400
    assert cache.quote(5.2, "Car") == 90700
    assert service.calls == 2 and cache.size() == 2


def test_lam_tron_cung_khoa_va_goi_dich_vu_voi_so_da_lam_tron():
    service, cache = make()
    assert cache.quote(5.24, "Bike") == 35400      # giá của 5,2 km, không phải của 5,24 km (35500)
    assert cache.quote(5.2, "Bike") == 35400
    assert cache.quote(5.8, "Bike") == 37900
    assert service.calls == 2 and cache.size() == 2


def test_reset_va_gio_cao_diem():
    service, cache = make()
    cache.quote(5.2, "Car")
    service.surge = 1.5
    assert cache.quote(5.2, "Car") == 90700        # chưa reset: vẫn giá cũ (đúng thiết kế)
    cache.reset()
    assert cache.size() == 0
    assert cache.quote(5.2, "Car") == 136100 and cache.size() == 1


def test_1000_lan_hoi_cung_khoa():
    service, cache = make()
    for _ in range(1000):
        cache.quote(5.2, "Car")
    assert service.calls == 1 and cache.size() == 1

"""Keep the measured shared startup drawdown and split spare space across the two checks."""

DRAWDOWN = 20_011_974_656


def headroom(whole, fair, growth, free, available_ram, installed, held, drawdown):
    if drawdown != DRAWDOWN or min(fair, growth, installed) < 0:
        raise ValueError("invalid epoch 162 startup geometry")
    free = min(free, whole["available_home"])
    base = max(whole["required_home"], whole["fifth162_joint_guard_requirement"], fair + growth)
    unarmed = min(whole["home_margin"], free - base) - drawdown
    cushion = min(drawdown, max(0, unarmed) // 2) if held is None else 0
    floor = max(installed, fair + cushion)
    required = max(base, floor + growth)
    disk = min(whole["home_margin"], free - required) - drawdown
    ram = min(whole["ram_margin"], min(available_ram, whole["available_ram"]) - whole["required_ram"])
    armed = (cushion > 0 and disk > 0) if held is None else floor == installed
    return dict(guard_floor=floor, minimum_fair_floor=fair, required_home=required, home_margin=disk,
                ram_margin=ram, required_ram=whole["required_ram"], startup_drawdown_bytes=drawdown,
                unarmed_home_margin=unarmed, prestart_armed_cushion=cushion,
                fits=bool(whole["fits"] and armed and min(disk,ram) >= 0))

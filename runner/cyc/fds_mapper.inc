static void fds_reset(void)
{
    for (unsigned slot = 0; slot < 6; ++slot)
        hw_cart.prg_off[slot] = MMC5_PRG_RAM | (0x2000u + slot * 0x1000u);
    map_prg4(6, 0);
    map_prg4(7, 1);
    map_chr8(0);
    fds_power_on();
}

bool cyc_load_fds(const uint8_t *bios, size_t bios_size, const uint8_t *image, size_t image_size,
                  const CycFdsOptions *options)
{
    CycFdsOptions defaults;
    if (!options) { cyc_fds_default_options(&defaults); options = &defaults; }
    if (!bios || bios_size != NES_FDS_BIOS_BYTES) return false;
    uint32_t prg_alloc, chr_alloc;
    uint8_t *prg = alloc_padded(bios, bios_size, &prg_alloc);
    uint8_t *chr = alloc_padded(NULL, NES_FDS_CHR_RAM_BYTES, &chr_alloc);
    if (!prg || !chr || !cyc_fds_load_media(image, image_size, options)) { free(prg); free(chr); return false; }
    free(hw_cart.prg);
    free(hw_cart.chr);
    memset(&hw_cart, 0, sizeof(hw_cart));
    nes_fds_cart_info(&hw_cart.info);
    hw_prg_modified = false;
    hw_prg_data_modified = false;
    hw_rom_reads_refresh();
    prg_hash_valid = false;
    hw_cart.prg = prg;
    hw_cart.prg_len = NES_FDS_BIOS_BYTES;
    hw_cart.prg_slots = prg_alloc / 4096;
    hw_cart.chr = chr;
    hw_cart.chr_len = NES_FDS_CHR_RAM_BYTES;
    hw_cart.chr_pages = chr_alloc / 1024;
    hw_cart.chr_ram = 1;
    hw_cart.chr_ram_len = NES_FDS_CHR_RAM_BYTES;
    hw_cart.mapper = NES_FDS_MAPPER;
    hw_cart.wram_len = NES_FDS_PRG_RAM_BYTES;
    hw_cart.mirroring = HW_MIRROR_VERTICAL;
    hw_cart_power_on();
    return true;
}

static int ram_add_fds_images(RamProgram *r, const char *path) {
    FILE *f = fopen(path, "rb");
    if (!f) { fprintf(stderr, "[cyc] cannot read the disk image %s\n", path); return -1; }
    fseek(f, 0, SEEK_END);
    long size = ftell(f);
    fseek(f, 0, SEEK_SET);
    uint8_t *data = (uint8_t *)malloc((size_t)size);
    bool ok = data && fread(data, 1, (size_t)size, f) == (size_t)size;
    fclose(f);
    const char *ext = strrchr(path, '.');
    bool qd = ext && (!strcmp(ext, ".qd") || !strcmp(ext, ".QD"));
    NesFdsImage img;
    if (!ok || !nes_fds_image(data, (size_t)size, qd ? NES_FDS_QD : NES_FDS_NONE, &img)) {
        fprintf(stderr, "[cyc] %s is not an FDS image\n", path);
        free(data);
        return -1;
    }
    int files = 0;
    for (unsigned side = 0; side < img.sides; ++side) {
        NesFdsSide s;
        NesFdsWalk w;
        if (!nes_fds_side_begin(&img, side, &s, &w)) continue;
        NesFdsFile file;
        while (nes_fds_next_file(&w, &file)) {
            if (file.type != 0 || !file.data || !file.size) continue;
            uint32_t lo = file.load_addr, hi = lo + file.size;
            char name[9];
            for (int k = 0; k < 8; ++k) {
                unsigned char c = (unsigned char)file.name[k];
                name[k] = c >= 0x20 && c < 0x7F && c != '"' && c != '\\' ? (char)c : '.';
            }
            name[8] = 0;
            if (lo < 0x800) {
                uint32_t end = hi < 0x800 ? hi : 0x800;
                ram_add_image(r, (uint16_t)lo, file.data, end - lo, false, "side %u file %u (%s%s) $%04X",
                              side, file.index, name, file.hidden ? ", hidden" : "", (unsigned)lo);
            }
            uint32_t plo = lo > 0x6000 ? lo : 0x6000, phi = hi < 0xE000 ? hi : 0xE000;
            if (r->fds && plo < phi)
                ram_add_image(r, (uint16_t)plo, file.data + (plo - lo), phi - plo, false, "side %u file %u (%s%s) $%04X",
                              side, file.index, name, file.hidden ? ", hidden" : "", (unsigned)plo);
            files++;
        }
    }
    free(data);
    return files;
}

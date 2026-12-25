// zlib_shim.c — minimal C-ABI shim for the Blood make_gltf_fixtures port: exposes zlib's
// compress2 so PNG IDAT bytes match Python's zlib.compress(data, 9) byte for byte
// (std.compress.deflate in Blood v0.0.22 emits a valid but different deflate stream).
#include <zlib.h>

long blood_zlib_compress2(unsigned char *dst, unsigned long dst_cap, const unsigned char *src, unsigned long src_len, int level) {
    unsigned long dl = dst_cap;
    int rc = compress2(dst, &dl, src, src_len, level);
    if (rc != 0) return -1;
    return (long)dl;
}

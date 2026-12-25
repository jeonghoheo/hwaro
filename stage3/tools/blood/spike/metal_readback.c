// metal_readback.c — minimal C-ABI shim for a Blood FFI spin: clears an 8x8 RGBA8Unorm
// Metal texture to a fixed color through a render pass (LoadOp=Clear) and copies it back
// to a shared buffer via a blit encoder. Pure ObjC runtime message sends (no .m file).
// Returns 0 on success; negative codes mark where it stopped; writes 256 bytes to out.

#include <objc/message.h>
#include <objc/runtime.h>
#include <stdint.h>
#include <string.h>

typedef void *idp;
typedef struct { double red; double green; double blue; double alpha; } ClearColor;
typedef struct { unsigned long x, y, z; } MOrigin;
typedef struct { unsigned long width, height, depth; } MSize;
typedef struct { MOrigin origin; MSize size; } MRegion;

extern idp MTLCreateSystemDefaultDevice(void);

static idp sel_cls(const char *name) {
    return (idp)objc_getClass(name);
}

static idp send0(idp o, const char *sel) {
    return ((idp (*)(idp, SEL))objc_msgSend)(o, sel_registerName(sel));
}

int metal_probe_clear_8x8(double r, double g, double b, double a, unsigned char *out) {
    if (out == 0) return -1;
    idp dev = MTLCreateSystemDefaultDevice();
    if (dev == 0) return -2;
    idp queue = send0(dev, "newCommandQueue");
    if (queue == 0) return -3;
    idp tdesc_cls = sel_cls("MTLTextureDescriptor");
    if (tdesc_cls == 0) return -4;
    // MTLPixelFormatRGBA8Unorm = 70
    idp tdesc = ((idp (*)(idp, SEL, unsigned long, unsigned long, unsigned long, signed char))objc_msgSend)(
        tdesc_cls, sel_registerName("texture2DDescriptorWithPixelFormat:width:height:mipmapped:"),
        70UL, 8UL, 8UL, 0);
    if (tdesc == 0) return -5;
    ((void (*)(idp, SEL, unsigned long))objc_msgSend)(tdesc, sel_registerName("setStorageMode:"), 0UL); // Shared
    idp tex = ((idp (*)(idp, SEL, idp))objc_msgSend)(dev, sel_registerName("newTextureWithDescriptor:"), tdesc);
    if (tex == 0) return -6;
    idp cb = send0(queue, "commandBuffer");
    if (cb == 0) return -8;
    idp rpd_cls = sel_cls("MTLRenderPassDescriptor");
    if (rpd_cls == 0) return -9;
    idp rpd = send0(rpd_cls, "renderPassDescriptor");
    if (rpd == 0) return -10;
    idp attachments = send0(rpd, "colorAttachments");
    if (attachments == 0) return -11;
    idp att = ((idp (*)(idp, SEL, unsigned long))objc_msgSend)(
        attachments, sel_registerName("objectAtIndexedSubscript:"), 0UL);
    if (att == 0) return -12;
    ((void (*)(idp, SEL, idp))objc_msgSend)(att, sel_registerName("setTexture:"), tex);
    ((void (*)(idp, SEL, unsigned long))objc_msgSend)(att, sel_registerName("setLoadAction:"), 2UL);   // Clear
    ((void (*)(idp, SEL, unsigned long))objc_msgSend)(att, sel_registerName("setStoreAction:"), 1UL);  // Store
    ClearColor cc = { r, g, b, a };
    ((void (*)(idp, SEL, ClearColor))objc_msgSend)(att, sel_registerName("setClearColor:"), cc);
    idp enc = ((idp (*)(idp, SEL, idp))objc_msgSend)(
        cb, sel_registerName("renderCommandEncoderWithDescriptor:"), rpd);
    if (enc == 0) return -13;
    ((void (*)(idp, SEL))objc_msgSend)(enc, sel_registerName("endEncoding"));
    ((void (*)(idp, SEL))objc_msgSend)(cb, sel_registerName("commit"));
    ((void (*)(idp, SEL))objc_msgSend)(cb, sel_registerName("waitUntilCompleted"));
    // MTLCommandBufferStatusCompleted = 4
    unsigned long status = ((unsigned long (*)(idp, SEL))objc_msgSend)(cb, sel_registerName("status"));
    if (status != 4UL) return -15;
    MRegion region = { { 0UL, 0UL, 0UL }, { 8UL, 8UL, 1UL } };
    ((void (*)(idp, SEL, void *, unsigned long, MRegion, unsigned long))objc_msgSend)(
        tex, sel_registerName("getBytes:bytesPerRow:fromRegion:mipmapLevel:"), (void *)out, 32UL, region, 0UL);
    return 0;
}
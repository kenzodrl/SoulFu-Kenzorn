#ifndef KZ_STORE_H
#define KZ_STORE_H
#include <stddef.h>
#include <stdint.h>
enum { KZ_EMPTY, KZ_OK, KZ_INVALID, KZ_RECOVER, KZ_IO, KZ_CONFIRM, KZ_SYNCWARN };
enum { KZ_MAX_BYTES = 530000 };
typedef struct { size_t n; unsigned char bytes[KZ_MAX_BYTES]; } KzFile;
typedef int (*KzValidate)(const KzFile *);
int kz_read(const char *, KzFile *, KzValidate);
int kz_status(const char *, KzValidate);
int kz_write(const char *, const KzFile *, KzValidate, int);
int kz_restore(const char *, KzValidate);
uint32_t kz_crc(const unsigned char *,size_t);
#ifdef KZ_TEST
extern int kz_fault;
#endif
#endif

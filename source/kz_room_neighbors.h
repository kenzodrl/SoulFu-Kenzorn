/* Sparse triangle adjacency for large SRF rooms. The old all-pairs pass
 * counted matching vertex occurrences in the lower-indexed triangle, then
 * appended neighbors in ascending index order (maximum eight per side).
 * Keep that exact behavior, including degenerate and non-manifold meshes.
 */
#ifndef KZ_ROOM_NEIGHBORS_H
#define KZ_ROOM_NEIGHBORS_H
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

static uint16_t kz_room_neighbor_read(const unsigned char *p)
{
    uint16_t v;
    memcpy(&v, p, sizeof v);
    return v;
}
static void kz_room_neighbor_write(unsigned char *p, uint16_t v)
{
    memcpy(p, &v, sizeof v);
}
static void kz_room_neighbor_append(unsigned char *tri, uint16_t other)
{
    uint16_t n = kz_room_neighbor_read(tri);
    if (n < 8) {
        kz_room_neighbor_write(tri + 2 + 2 * n, other);
        kz_room_neighbor_write(tri, n + 1);
    }
}
static int kz_room_neighbor_compare(const void *a, const void *b)
{
    uint16_t x = *(const uint16_t *)a, y = *(const uint16_t *)b;
    return (x > y) - (x < y);
}
/* Return zero only if scratch allocation fails, before modifying any triangle. */
static int kz_room_fill_neighbors(unsigned char *triangles, unsigned int count)
{
    int *heads, *next;
    unsigned char *matches;
    uint16_t *touched, *candidates;
    unsigned int i, k, l, j, nt, nc;
    uint16_t v[3];
    int node;
    if (!count) return 1;
    heads = (int *)malloc(65536u * sizeof *heads);
    next = (int *)malloc(3u * count * sizeof *next);
    matches = (unsigned char *)calloc(count, sizeof *matches);
    touched = (uint16_t *)malloc(count * sizeof *touched);
    candidates = (uint16_t *)malloc(count * sizeof *candidates);
    if (!heads || !next || !matches || !touched || !candidates) {
        free(heads); free(next); free(matches); free(touched); free(candidates);
        return 0;
    }
    for (i = 0; i < 65536u; ++i) heads[i] = -1;
    for (i = 0; i < count; ++i) {
        unsigned char *tri = triangles + 32u * i;
        for (k = 0; k < 3; ++k) v[k] = kz_room_neighbor_read(tri + 18 + 2 * k);
        nt = nc = 0;
        /* Query prior occurrences once per distinct vertex of this triangle. */
        for (k = 0; k < 3; ++k) {
            for (l = 0; l < k && v[l] != v[k]; ++l) {}
            if (l < k) continue;
            for (node = heads[v[k]]; node >= 0; node = next[node]) {
                j = (unsigned int)node / 3u;
                if (!matches[j]) touched[nt++] = (uint16_t)j;
                if (++matches[j] == 2) candidates[nc++] = (uint16_t)j;
            }
        }
        /* Earlier triangles must be processed in exactly the original order:
         * the first eight matches determine strip generation for both sides. */
        if (nc > 1) qsort(candidates, nc, sizeof *candidates, kz_room_neighbor_compare);
        for (k = 0; k < nc; ++k) {
            j = candidates[k];
            kz_room_neighbor_append(triangles + 32u * j, (uint16_t)i);
            kz_room_neighbor_append(tri, (uint16_t)j);
        }
        for (k = 0; k < nt; ++k) matches[touched[k]] = 0;
        /* Store every vertex occurrence (even duplicates) as the old pass did. */
        for (k = 0; k < 3; ++k) {
            node = (int)(3u * i + k);
            next[node] = heads[v[k]];
            heads[v[k]] = node;
        }
    }
    free(heads); free(next); free(matches); free(touched); free(candidates);
    return 1;
}
#endif

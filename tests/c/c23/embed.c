#define K "k.bin"
#if !defined(__has_embed) || __has_embed(K) != __STDC_EMBED_FOUND__ || __has_embed(K limit(0)) != __STDC_EMBED_EMPTY__
#error probe
#endif
#if __has_embed("absent.bin") || __has_embed("empty.bin") != 2
#error empty
#endif
unsigned char a[] = {
#embed K prefix(12,) limit(1+1) suffix(,67)
};
int b[] = {
#embed "empty.bin" if_empty(67)
};
int main(void) { return sizeof a != 4 || a[0]!=12 || a[1] || a[2]!=255 || a[3]!=67 || b[0]!=67; }

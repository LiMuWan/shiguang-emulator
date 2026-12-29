package k21.retro;

/** Tracks logical MR keys (0..20) individually. All calls on one input/UI thread. */
public final class MrpKeys {
    private int held;

    public boolean accept(int key, boolean down, int repeats) {
        if (key<0 || key>20 || (down && repeats!=0)) return false;
        int bit=1<<key;
        if (((held & bit)!=0)==down) return false;
        held^=bit;
        return true;
    }

    /** Returns the next key that must receive a synthetic break on focus loss. */
    public int releaseNext() {
        if (held==0) return -1;
        int next=Integer.numberOfTrailingZeros(held);
        held&=held-1;
        return next;
    }
}

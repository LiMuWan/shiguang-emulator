package cn.shiguang.k21;

import java.util.Random;

/** One main-thread instance. Fixed-size tail storage. Input buffered by at most one turn. */
public final class Snake {
    public static final int W = 16, H = 16, UP = 0, RIGHT = 1, DOWN = 2, LEFT = 3;
    private final int[] body = new int[W*H];
    private final Random random;
    private int moving, next, size, food;
    private boolean over, paused;

    public Snake(long seed) { random = new Random(seed); reset(); }

    public void reset() {
        size = 3;
        for (int i = 0; i < size; ++i) body[i] = 8*W+8-i;
        over = paused = false;
        moving = next = RIGHT;
        placeFood();
    }

    private boolean occupied(int cell, int count) {
        for (int i = 0; i < count; ++i) if (body[i] == cell) return true;
        return false;
    }

    private void placeFood() {
        int pick = random.nextInt(body.length-size);
        for (int cell = 0; cell < body.length; cell++) {
            if (!occupied(cell, size) && pick-- == 0) { food = cell; return; }
        }
    }

    public void turn(int d) {
        if (d >= UP && d <= LEFT && next == moving && ((d+2)%4 != moving) && !paused && !over)
            next = d;
    }

    public void tick() {
        if (over || paused) return;
        moving = next;
        int x = body[0]%W, y = body[0]/W;
        if (moving == LEFT) x--;
        if (moving == RIGHT) x++;
        if (moving == UP) y--;
        if (moving == DOWN) y++;
        int head = W*y+x;
        boolean grow = head == food;
        // Moving into the vacated tail cell is legal.
        if (x<0 || x>=W || y<0 || y>=H || occupied(head, grow ? size : size-1)) {
            over = true;
            return;
        }
        if (grow) size++;
        System.arraycopy(body, 0, body, 1, size-1);
        body[0] = head;
        if (size == body.length) { over = true; food = -1; }
        else if (grow) placeFood();
    }

    public int food() { return food; }
    public int cell(int i) { if (i < 0 || i >= size) throw new IndexOutOfBoundsException(); return body[i]; }
    public int size() { return size; }
    public int score() { return size-3; }
    public boolean ended() { return over; }
    public boolean paused() { return paused; }
    public void pause() { paused = true; }
    public void toggle() { if (over) reset(); else paused = !paused; }
}

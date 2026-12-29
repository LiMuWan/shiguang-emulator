import cn.shiguang.k21.Snake;
import java.util.*;
public class SnakeTest {
    public static void main(String[] args) {
        Snake s = new Snake(16);
        int start = s.cell(0);
        s.turn(Snake.LEFT);
        s.tick();
        assert s.cell(0) == start + 1;
        s.turn(Snake.DOWN);
        s.turn(Snake.LEFT);
        s.tick();
        assert s.cell(0) == start + 1 + Snake.W;
        s.pause(); s.turn(Snake.RIGHT); s.tick();
        assert s.cell(0) == start + 1 + Snake.W;
        s.toggle();
        for(int i = 0; i<20; ++i) s.tick();
        assert s.ended();
        s.toggle();
        assert !s.ended() && s.score()==0;
        Random r = new Random(0);
        int eaten = 0;
        for (int i=0;i<100000;i++) {
            if (s.ended()) s.reset();
            int old = s.score();
            s.turn(r.nextInt(4));
            s.tick();
            assert s.score() >= old && s.score() <= old+1;
            eaten += s.score()-old;
            Set<Integer> cells = new HashSet<>();
            for(int j=0;j<s.size();++j) {
                assert cells.add(s.cell(j));
                assert s.cell(j)>=0 && s.cell(j)<Snake.W*Snake.H && s.cell(j)!=s.food();
            }
        }
        assert eaten > 0;
        System.out.println("Snake PASS, 100000 steps, foods eaten="+eaten);
    }
}

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[2]
SOURCE = REPO / 'app/src/main/cpp/waylandcomp/src/compositor.c'


def extract_block(source, start_marker, end_marker='\n}\n'):
    start = source.index(start_marker)
    return source[start:source.index(end_marker, start) + len(end_marker)]


HARNESS = r'''
#include <assert.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#define BTN_LEFT 0x110
#define WL_POINTER_FRAME_SINCE_VERSION 5
#define WL_POINTER_BUTTON_STATE_RELEASED 0
#define WL_POINTER_BUTTON_STATE_PRESSED 1

typedef int32_t wl_fixed_t;
struct wl_list { struct wl_list *prev, *next; };
struct wl_client { int id; };
struct wl_resource { struct wl_client *client; int version; };
struct wl_display { int unused; };
struct surface { struct wl_resource *resource; int placed, x, y; };
struct seat_pointer { struct wl_resource *ptr, *focus; };
struct constraint { int is_lock; struct surface *surface; double min_x, max_x, min_y, max_y; };

#define wl_container_of(ptr, sample, member) \
    ((__typeof__(sample))((char *)(ptr) - __builtin_offsetof(__typeof__(*sample), member)))
#define wl_list_for_each(pos, head, member) \
    for (pos = wl_container_of((head)->next, pos, member); \
         &pos->member != (head); \
         pos = wl_container_of(pos->member.next, pos, member))

static void wl_list_init(struct wl_list *list) {
    list->prev = list;
    list->next = list;
}

static void wl_list_insert(struct wl_list *list, struct wl_list *elm) {
    elm->prev = list;
    elm->next = list->next;
    list->next = elm;
    elm->next->prev = elm;
}

@RELATIVE_STRUCT@
static struct wl_list g_relative_pointers;

static struct wl_client client_a = {1};
static struct wl_resource surface_a = {&client_a, 7};
static struct wl_resource pointer_a = {&client_a, 7};
static struct wl_resource rel_res_a = {&client_a, 1};
static struct surface win_a = {&surface_a, 1, 10, 20};
static struct seat_pointer g_ptrs[1] = {{&pointer_a, NULL}};
static int g_nptrs = 1;
static struct wl_display *g_display;
static struct constraint *g_active_constraint;
static struct surface *g_desktop, *g_grab, *g_key_target, *g_ime_click;
static double g_ptr_x, g_ptr_y, g_raw_x, g_raw_y;
static int g_ptr_known, g_raw_valid;
static atomic_int g_cursor_composite;

enum { EV_ENTER, EV_LEAVE, EV_MOTION, EV_REL_MOTION, EV_BUTTON, EV_FRAME };
struct event {
    int kind;
    wl_fixed_t x, y;
    uint32_t button, state;
};
static struct event events[32];
static int nevents;

static void record(int kind, wl_fixed_t x, wl_fixed_t y, uint32_t button, uint32_t state) {
    assert(nevents < 32);
    events[nevents++] = (struct event){kind, x, y, button, state};
}

static void scene_size(int *w, int *h) { *w = 1920; *h = 1080; }
static void vkp_output_size(int *w, int *h) { *w = 0; *h = 0; }
static int vkp_scene_to_output(double sx, double sy, double *ox, double *oy) {
    (void)sx; (void)sy; (void)ox; (void)oy;
    return 0;
}
static int vkp_zoom_pan_cursor(double ox, double oy) { (void)ox; (void)oy; return 0; }
static struct surface *toplevel_at(double x, double y) { (void)x; (void)y; return &win_a; }
static void confine_clamp(struct constraint *k, double *x, double *y) {
    if (*x < k->min_x) *x = k->min_x;
    if (*x > k->max_x) *x = k->max_x;
    if (*y < k->min_y) *y = k->min_y;
    if (*y > k->max_y) *y = k->max_y;
}
static void schedule_render(void) {}
static void publish_query_state(void) {}
static void constraints_focus_entered(struct wl_resource *target, struct wl_client *client) {
    (void)target; (void)client;
}
static void droiddeck_text_input_refocus(void) {}
static void wl_display_flush_clients(struct wl_display *display) { (void)display; }
static uint32_t now_ms(void) { return 100; }
static int64_t droiddeck_clock_domain_now_ns(void) { return 100000000LL; }
static uint32_t wl_display_next_serial(struct wl_display *display) { (void)display; return 1; }
static int wl_resource_get_version(struct wl_resource *r) { return r->version; }
static struct wl_client *wl_resource_get_client(struct wl_resource *r) { return r->client; }
static wl_fixed_t wl_fixed_from_double(double d) { return (wl_fixed_t)(d * 256.0); }

static void wl_pointer_send_enter(struct wl_resource *p, uint32_t serial, struct wl_resource *s,
                                  wl_fixed_t x, wl_fixed_t y) {
    (void)p; (void)serial; (void)s;
    record(EV_ENTER, x, y, 0, 0);
}
static void wl_pointer_send_leave(struct wl_resource *p, uint32_t serial, struct wl_resource *s) {
    (void)p; (void)serial; (void)s;
    record(EV_LEAVE, 0, 0, 0, 0);
}
static void wl_pointer_send_motion(struct wl_resource *p, uint32_t t, wl_fixed_t x, wl_fixed_t y) {
    (void)p; (void)t;
    record(EV_MOTION, x, y, 0, 0);
}
static void wl_pointer_send_button(struct wl_resource *p, uint32_t serial, uint32_t t, uint32_t button,
                                   uint32_t state) {
    (void)p; (void)serial; (void)t;
    record(EV_BUTTON, 0, 0, button, state);
}
static void wl_pointer_send_frame(struct wl_resource *p) {
    (void)p;
    record(EV_FRAME, 0, 0, 0, 0);
}
static void zwp_relative_pointer_v1_send_relative_motion(struct wl_resource *r, uint32_t ut_hi, uint32_t ut_lo,
                                                         wl_fixed_t dx, wl_fixed_t dy,
                                                         wl_fixed_t udx, wl_fixed_t udy) {
    (void)r; (void)ut_hi; (void)ut_lo;
    assert(dx == udx && dy == udy);
    record(EV_REL_MOTION, dx, dy, 0, 0);
}

@FUNCTIONS@

int main(int argc, char **argv) {
    assert(argc == 2);
    wl_list_init(&g_relative_pointers);
    struct relative_pointer rp = {.resource = &rel_res_a, .pointer = &pointer_a};
    wl_list_insert(g_relative_pointers.prev, &rp.link);

    pointer_event(100.0, 200.0, 0, 0);
    nevents = 0;

    if (!strcmp(argv[1], "unlocked")) {
        pointer_delta(40.0, -30.0);
        assert(g_ptr_x == 140.0 && g_ptr_y == 170.0);
        assert(nevents == 3);
        assert(events[0].kind == EV_REL_MOTION);
        assert(events[0].x == wl_fixed_from_double(40.0) && events[0].y == wl_fixed_from_double(-30.0));
        assert(events[1].kind == EV_MOTION);
        assert(events[1].x == wl_fixed_from_double(130.0) && events[1].y == wl_fixed_from_double(150.0));
        assert(events[2].kind == EV_FRAME);
    } else if (!strcmp(argv[1], "confined")) {
        struct constraint confine = {
            .is_lock = 0, .surface = &win_a,
            .min_x = 10.0, .max_x = 120.0, .min_y = 20.0, .max_y = 250.0,
        };
        g_active_constraint = &confine;
        pointer_delta(50.0, 15.0);
        assert(g_ptr_x == 120.0 && g_ptr_y == 215.0);
        assert(nevents == 3);
        assert(events[0].kind == EV_REL_MOTION);
        assert(events[0].x == wl_fixed_from_double(50.0) && events[0].y == wl_fixed_from_double(15.0));
        assert(events[1].kind == EV_MOTION);
        assert(events[1].x == wl_fixed_from_double(110.0) && events[1].y == wl_fixed_from_double(195.0));
        assert(events[2].kind == EV_FRAME);
    } else if (!strcmp(argv[1], "locked")) {
        struct constraint lock = {.is_lock = 1, .surface = &win_a};
        g_active_constraint = &lock;
        pointer_delta(25.0, -10.0);
        assert(g_ptr_x == 100.0 && g_ptr_y == 200.0);
        assert(nevents == 2);
        assert(events[0].kind == EV_REL_MOTION);
        assert(events[0].x == wl_fixed_from_double(25.0) && events[0].y == wl_fixed_from_double(-10.0));
        assert(events[1].kind == EV_FRAME);

        nevents = 0;
        pointer_event(300.0, 400.0, 0, 0);
        assert(g_ptr_x == 100.0 && g_ptr_y == 200.0);
        assert(nevents == 2);
        assert(events[0].kind == EV_REL_MOTION);
        assert(events[0].x == wl_fixed_from_double(200.0) && events[0].y == wl_fixed_from_double(200.0));
        assert(events[1].kind == EV_FRAME);
    } else {
        assert(!strcmp(argv[1], "button"));
        pointer_delta(15.0, 5.0);
        nevents = 0;
        pointer_button(BTN_LEFT, 1);
        assert(g_ptr_x == 115.0 && g_ptr_y == 205.0);
        assert(nevents == 2);
        assert(events[0].kind == EV_BUTTON);
        assert(events[0].button == BTN_LEFT && events[0].state == WL_POINTER_BUTTON_STATE_PRESSED);
        assert(events[1].kind == EV_FRAME);
    }
    return 0;
}
'''


class WaylandcompPointerMotionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        compiler = shutil.which(os.environ.get('CC', 'cc'))
        if compiler is None:
            raise unittest.SkipTest('A host C compiler is required')
        source = SOURCE.read_text()
        relative_struct = extract_block(source, 'struct relative_pointer {', '\n};\n')
        for_each_ptr_start = source.index('#define for_each_pointer_of(client, sp)')
        for_each_ptr = source[for_each_ptr_start:source.index('#define for_each_keyboard_of', for_each_ptr_start)]
        functions = (
            extract_block(source, 'static struct seat_pointer *pointer_for(struct wl_client *client) {')
            + for_each_ptr
            + ''.join(extract_block(source, sig) for sig in (
                'static void pointer_focus(struct wl_resource *target, wl_fixed_t fx, wl_fixed_t fy) {',
                'static int send_relative_motion(struct wl_client *client, double dx, double dy) {',
                'static void pointer_input(double x, double y, int relative, uint32_t button, int pressed) {',
                'static void pointer_event(double x, double y, uint32_t button, int pressed) {',
                'static void pointer_delta(double dx, double dy) {',
                'static void pointer_button(uint32_t button, int pressed) {',
            ))
        )
        cls.temp = tempfile.TemporaryDirectory(prefix='droiddeck-waylandcomp-pointer-')
        cls.addClassCleanup(cls.temp.cleanup)
        folder = Path(cls.temp.name)
        harness_path = folder / 'harness.c'
        harness_path.write_text(
            HARNESS.replace('@RELATIVE_STRUCT@', relative_struct).replace('@FUNCTIONS@', functions)
        )
        cls.binary = folder / 'waylandcomp-pointer-test'
        subprocess.run(
            [compiler, '-std=c11', '-Wall', '-Wextra', '-Werror', str(harness_path), '-o', str(cls.binary)],
            check=True, capture_output=True, text=True,
        )

    def check_case(self, case):
        result = subprocess.run([str(self.binary), case], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_unlocked_client_with_relative_pointer_receives_motion_and_relative_deltas(self):
        self.check_case('unlocked')

    def test_confined_client_with_relative_pointer_receives_clamped_motion_and_relative_deltas(self):
        self.check_case('confined')

    def test_locked_client_receives_only_relative_deltas_without_pointer_motion(self):
        self.check_case('locked')

    def test_button_press_does_not_emit_zero_delta_motion(self):
        self.check_case('button')


if __name__ == '__main__':
    unittest.main()

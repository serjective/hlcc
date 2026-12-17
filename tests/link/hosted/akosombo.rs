use std::cell::Cell;
use std::panic;
use std::sync::atomic::{AtomicUsize, Ordering};
use std::thread;

thread_local! {
    static VALUE: Cell<usize> = const { Cell::new(60) };
    static DROPS: Cell<usize> = const { Cell::new(0) };
}
static FINISHED: AtomicUsize = AtomicUsize::new(0);
// Several pages past initialized data. None may become file-backed when
// rustc strips debug information and rewrites the link-edit segment.
static ZEROES: [AtomicUsize; 8192] = [const { AtomicUsize::new(0) }; 8192];

struct Guard;

impl Drop for Guard {
    fn drop(&mut self) {
        DROPS.set(DROPS.get() + 1);
    }
}

#[inline(never)]
fn fail(value: usize) {
    let _guard = Guard;
    panic::panic_any(value);
}

#[inline(never)]
fn worker(delta: usize) -> usize {
    let before = VALUE.replace(VALUE.get() + delta);
    assert_eq!(before, 60);
    let error = panic::catch_unwind(|| fail(VALUE.get())).unwrap_err();
    assert_eq!(DROPS.get(), 1);
    FINISHED.fetch_add(1, Ordering::SeqCst);
    *error.downcast::<usize>().unwrap()
}

fn main() {
    for value in &ZEROES {
        assert_eq!(value.load(Ordering::Relaxed), 0);
    }
    if !cfg!(test) {
        panic::set_hook(Box::new(|_| {}));
    }
    let jobs: Vec<_> = (1..=7).map(|n| thread::spawn(move || worker(n))).collect();
    let values: Vec<_> = jobs.into_iter().map(|job| job.join().unwrap()).collect();
    assert_eq!(values, (61..=67).collect::<Vec<_>>());
    assert_eq!(FINISHED.load(Ordering::SeqCst), 7);
    assert_eq!((VALUE.get(), DROPS.get()), (60, 0));
    println!("Akosombo {:?}", values);
}

#[test]
fn unwind_in_workers() {
    main();
}

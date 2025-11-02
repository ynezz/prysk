Test timeout functionality

Set up prysk alias and test directory:

  $ . "$TESTDIR"/setup.sh
  $ mkdir -p tests

Create a quick test that completes immediately:

  $ cat > tests/quick.t << 'EOF'
  >   $ echo "quick test"
  >   quick test
  > EOF

Create a slow test that takes 1 second:

  $ cat > tests/slow.t << 'EOF'
  >   $ sleep 1
  >   $ echo "done"
  >   done
  > EOF

Create another quick test:

  $ cat > tests/another.t << 'EOF'
  >   $ echo "another test"
  >   another test
  > EOF

Test without timeout - all tests should pass:

  $ prysk tests/quick.t tests/another.t -v
  tests/quick.t: passed
  tests/another.t: passed
  # Ran 2 tests, 0 skipped, 0 failed, 0 interrupted.

Test with timeout that allows completion:

  $ prysk tests/quick.t --timeout 2 -v
  tests/quick.t: passed
  # Ran 1 tests, 0 skipped, 0 failed, 0 interrupted.

Test with timeout that interrupts slow test:

  $ prysk tests/slow.t --timeout 1 -v
  tests/slow.t: interrupted
  # Ran 1 tests, 0 skipped, 0 failed, 1 interrupted.

Test with multiple tests where timeout interrupts:

  $ prysk tests/quick.t tests/slow.t tests/another.t --timeout 1 -v
  tests/quick.t: passed
  tests/slow.t: interrupted
  tests/another.t: interrupted
  # Ran 3 tests, 0 skipped, 0 failed, 2 interrupted.

Test non-verbose output with timeout:

  $ prysk tests/quick.t tests/slow.t tests/another.t --timeout 1
  .ii
  # Ran 3 tests, 0 skipped, 0 failed, 2 interrupted.

Test that timeout doesn't count as failure (exit code 0):

  $ prysk tests/quick.t tests/slow.t --timeout 1
  .i
  # Ran 2 tests, 0 skipped, 0 failed, 1 interrupted.

Create a failing test:

  $ cat > tests/fail.t << 'EOF'
  >   $ echo "wrong"
  >   right
  > EOF

Test that failures are distinct from interruptions:

  $ prysk tests/quick.t tests/fail.t tests/slow.t --timeout 1 -v
  tests/quick.t: passed
  tests/fail.t: failed
  --- tests/fail.t
  +++ tests/fail.t.err
  @@ -1,2 +1,2 @@
     $ echo "wrong"
  -  right
  +  wrong
  tests/slow.t: interrupted
  # Ran 3 tests, 0 skipped, 1 failed, 1 interrupted.
  [1]

Test timeout with skipped test:

  $ cat > tests/skip.t << 'EOF'
  >   $ exit 80
  > EOF

  $ prysk tests/quick.t tests/skip.t tests/slow.t --timeout 1 -v
  tests/quick.t: passed
  tests/skip.t: skipped
  tests/slow.t: interrupted
  # Ran 3 tests, 1 skipped, 0 failed, 1 interrupted.

Clean up:

  $ rm -rf tests


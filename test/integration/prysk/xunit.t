Set up prysk alias and example tests:

  $ . "$TESTDIR"/setup.sh

xUnit XML output:

  $ prysk -q -v --xunit-file=prysk.xml examples
  examples/bare.t: passed
  examples/empty.t: empty
  examples/env.t: passed
  examples/fail.t: failed
  examples/missingeol.t: passed
  examples/skip.t: skipped
  examples/test.t: passed
  # Ran 7 tests, 2 skipped, 1 failed, 0 interrupted.
  [1]
  $ cat prysk.xml
  <?xml version="1.0" encoding="utf-8"?>
  <testsuite name="prysk"
             tests="7"
             failures="1"
             errors="0"
             skipped="2"
             timestamp="\d+-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\+\d{2}:\d{2}" (re)
             hostname="[^"]+" (re)
             time="\d+\.\d{6}"> (re)
    <testcase classname="examples/bare.t"
              name="bare.t"
              time="\d+\.\d{6}"/> (re)
    <testcase classname="examples/empty.t"
              name="empty.t"
              time="\d+\.\d{6}"> (re)
      <skipped/>
    </testcase>
    <testcase classname="examples/env.t"
              name="env.t"
              time="\d+\.\d{6}"/> (re)
    <testcase classname="examples/fail.t"
              name="fail.t"
              time="\d+\.\d{6}"> (re)
      <failure><![CDATA[--- examples/fail.t
  +++ examples/fail.t.err
  @@ -1,18 +1,18 @@
   Output needing escaping:
   
     $ printf '\00\01\02\03\04\05\06\07\010\011\013\014\016\017\020\021\022\n'
  -  foo
  \+  \\x00\\x01\\x02\\x03\\x04\\x05\\x06\\x07\\x08\\t\\x0b\\x0c\\x0e\\x0f\\x10\\x11\\x12 \(esc\) (re)
     $ printf '\023\024\025\026\027\030\031\032\033\034\035\036\037\040\047\n'
  -  bar
  \+  \\x13\\x14\\x15\\x16\\x17\\x18\\x19\\x1a\\x1b\\x1c\\x1d\\x1e\\x1f ' \(esc\) (re)
   
   Wrong output and bad regexes:
   
     $ echo 1
  -  2
  +  1
     $ printf '1\nfoo\n1\n'
  -  +++ (re)
  -  foo\ (re)
  -   (re)
  +  1
  +  foo
  +  1
   
   Filler to force a second diff hunk:
   
  @@ -20,5 +20,6 @@
   Offset regular expression:
   
     $ printf 'foo\n\n1\n'
  +  foo
     
     \d (re)
  ]]></failure>
    </testcase>
    <testcase classname="examples/missingeol.t"
              name="missingeol.t"
              time="\d+\.\d{6}"/> (re)
    <testcase classname="examples/skip.t"
              name="skip.t"
              time="\d+\.\d{6}"> (re)
      <skipped/>
    </testcase>
    <testcase classname="examples/test.t"
              name="test.t"
              time="\d+\.\d{6}"/> (re)
  </testsuite>
  $ rm prysk.xml examples/fail.t.err

xUnit XML output with timeout - interrupted tests should appear as errors:

  $ mkdir -p tests
  $ cat > tests/quick.t << 'EOF'
  >   $ echo "quick test"
  >   quick test
  > EOF
  $ cat > tests/slow.t << 'EOF'
  >   $ sleep 1
  >   $ echo "done"
  >   done
  > EOF

  $ prysk -q -v --timeout 1 --xunit-file=timeout.xml tests
  tests/quick.t: passed
  tests/slow.t: interrupted
  # Ran 2 tests, 0 skipped, 0 failed, 1 interrupted.
  $ cat timeout.xml
  <?xml version="1.0" encoding="utf-8"?>
  <testsuite name="prysk"
             tests="2"
             failures="0"
             errors="1"
             skipped="0"
             timestamp="\d+-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\+\d{2}:\d{2}" (re)
             hostname="[^"]+" (re)
             time="\d+\.\d{6}"> (re)
    <testcase classname="tests/quick.t"
              name="quick.t"
              time="\d+\.\d{6}"/> (re)
    <testcase classname="tests/slow.t"
              name="slow.t"
              time="\d+\.\d{6}"> (re)
      <error type="Timeout" message="Testsuite global timeout exceeded">
             Testsuite exceeded global timeout of 1 seconds
     </error>
    </testcase>
  </testsuite>
  $ rm timeout.xml

xUnit XML output with timeout and mixed test outcomes:

  $ cat > tests/fail.t << 'EOF'
  >   $ echo "wrong"
  >   right
  > EOF
  $ cat > tests/skip.t << 'EOF'
  >   $ exit 80
  > EOF

  $ prysk -q -v --timeout 1 --xunit-file=mixed.xml tests
  tests/fail.t: failed
  tests/quick.t: passed
  tests/skip.t: skipped
  tests/slow.t: interrupted
  # Ran 4 tests, 1 skipped, 1 failed, 1 interrupted.
  [1]
  $ cat mixed.xml
  <?xml version="1.0" encoding="utf-8"?>
  <testsuite name="prysk"
             tests="4"
             failures="1"
             errors="1"
             skipped="1"
             timestamp="\d+-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\+\d{2}:\d{2}" (re)
             hostname="[^"]+" (re)
             time="\d+\.\d{6}"> (re)
    <testcase classname="tests/fail.t"
              name="fail.t"
              time="\d+\.\d{6}"> (re)
      <failure><![CDATA[--- tests/fail.t
  +++ tests/fail.t.err
  @@ -1,2 +1,2 @@
     $ echo "wrong"
  -  right
  +  wrong
  ]]></failure>
    </testcase>
    <testcase classname="tests/quick.t"
              name="quick.t"
              time="\d+\.\d{6}"/> (re)
    <testcase classname="tests/skip.t"
              name="skip.t"
              time="\d+\.\d{6}"> (re)
      <skipped/>
    </testcase>
    <testcase classname="tests/slow.t"
              name="slow.t"
              time="\d+\.\d{6}"> (re)
      <error type="Timeout" message="Testsuite global timeout exceeded">
             Testsuite exceeded global timeout of 1 seconds
     </error>
    </testcase>
  </testsuite>
  $ rm -rf tests mixed.xml tests/fail.t.err

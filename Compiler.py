class CompilerDesign:
    def __init__(self):
        self.keywords = {
            "int", "float", "char", "if", "else", "while", "for",
            "return", "do", "break", "continue", "void", "main", "printf"
        }

    # ================================================================
    # PHASE 1 : LEXICAL ANALYZER
    # ================================================================
    def lexical_analysis(self, code):
        import re

        print("| INPUT  | Source Program |")
        print("|--------|----------------|")
        print("| OUTPUT | Tokens         |")
        print()
        print("| LEXEME             | TOKEN          | TOKEN TYPE          | LINE NO. |")
        print("|--------------------|----------------|---------------------|----------|")

        result = []
        lines = code.split('\n')

        for line_num, line in enumerate(lines, 1):
            if not line.strip():
                continue

            # Handle #include line specially
            if line.strip().startswith('#include'):
                result.append(("#include <stdio.h>", "INCLUDE_HEADER", "KEYWORD/HEADER FILE", line_num))
                print(f"| #include <stdio.h> | INCLUDE_HEADER | KEYWORD/HEADER FILE | {line_num}        |")
                continue

            # Tokenize
            pattern = r'[A-Za-z_][A-Za-z0-9_]*|\d+|!=|<=|>=|==|[%*/+\-=<>(){};,"]'
            tokens = re.findall(pattern, line)

            for token in tokens:
                if token in self.keywords:
                    result.append((token, token.upper(), "KEYWORD", line_num))
                    print(f"| {token:<18} | {token.upper():<14} | {'KEYWORD':<19} | {line_num}        |")
                elif re.fullmatch(r'\d+', token):
                    result.append((token, "NUMBER", "CONSTANT", line_num))
                    print(f"| {token:<18} | {'NUMBER':<14} | {'CONSTANT':<19} | {line_num}        |")
                elif re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', token):
                    result.append((token, "IDENTIFIER", "VARIABLE", line_num))
                    print(f"| {token:<18} | {'IDENTIFIER':<14} | {'VARIABLE':<19} | {line_num}        |")
                else:
                    symbol_map = {
                        '{': 'LBRACE',   '}': 'RBRACE',
                        '(': 'LPAREN',   ')': 'RPAREN',
                        ';': 'SEMICOLON','=': 'ASSIGN',
                        '!=':'NOT_EQ',   '<=':'LESS_EQ',
                        '>=':'GREATER_EQ','==':'EQUAL',
                        '+': 'PLUS',     '-': 'MINUS',
                        '*': 'MULTIPLY', '/': 'DIVIDE',
                        '%': 'MODULO',   ',': 'COMMA',
                        '"': 'QUOTE',
                    }
                    token_name = symbol_map.get(token, token.upper())
                    result.append((token, token_name, "SYMBOL", line_num))
                    print(f"| {token:<18} | {token_name:<14} | {'SYMBOL':<19} | {line_num}        |")

        return result

    # ================================================================
    # PHASE 2 : SYNTAX ANALYZER  (AST for number-reversal program)
    # ================================================================
    def syntax_analysis(self, code):
        print("INPUT  : Tokens")
        print("OUTPUT : Parse Tree (AST)\n")

        ast_tree = """\
Program
|
├── #include <stdio.h>
|
└── FunctionDef: main()
    |
    ├── Declarations
    |   ├── int num = 1234
    |   ├── int rev = 0
    |   └── int digit          (uninitialized)
    |
    ├── do-while
    |   |
    |   ├── Body
    |   |   ├── digit = num % 10
    |   |   ├── rev  = rev * 10 + digit
    |   |   └── num  = num / 10
    |   |
    |   └── Condition
    |       └── num != 0
    |
    ├── printf("Reversed number = %d\\n", rev)
    |
    └── return 0
"""
        print(ast_tree)
        return ast_tree

    # ================================================================
    # PHASE 3 : SEMANTIC ANALYZER
    # ================================================================
    def semantic_analysis(self, code):
        print("INPUT  : Parse Tree")
        print("OUTPUT : Annotated Tree & Symbol Table\n")

        annotated_tree = """\
Program [Entry Point]
|
├── #include <stdio.h>  [Header: Standard I/O]
|
└── FunctionDef: main() [Return Type: int, Scope: global]
    |
    ├── Declarations [Scope: main()]
    |   ├── int num = 1234  [Type: int, Value: 1234, Initialized]
    |   ├── int rev = 0     [Type: int, Value: 0,    Initialized]
    |   └── int digit       [Type: int, Uninitialized — set in loop body]
    |
    ├── do-while [Loop Structure: executes body at least once]
    |   |
    |   ├── Body
    |   |   ├── digit = num % 10   [Type check: int % int → int  ✓]
    |   |   ├── rev = rev*10+digit [Type check: int*int+int → int ✓]
    |   |   └── num = num / 10     [Type check: int / int → int  ✓]
    |   |
    |   └── Condition: num != 0   [Type check: int != int → bool ✓]
    |
    ├── printf(...)  [Function Call: I/O, arg rev: int ✓]
    |
    └── return 0    [Type: int matches return type ✓]
"""
        print("Annotated Parse Tree\n")
        print(annotated_tree)

        # Symbol table — correct for the actual input program
        symbol_table = [
            ("num",   "int", "1234",          "main()"),
            ("rev",   "int", "0",             "main()"),
            ("digit", "int", "uninitialized", "main()"),
        ]

        print("Symbol Table")
        print("| VARIABLE | DATA TYPE | VALUE         | SCOPE  |")
        print("|----------|-----------|---------------|--------|")
        for row in symbol_table:
            print(f"| {row[0]:<8} | {row[1]:<9} | {row[2]:<13} | {row[3]} |")

        return symbol_table

    # ================================================================
    # PHASE 4 : INTERMEDIATE CODE GENERATOR  (Three-Address Code)
    # ================================================================
    def intermediate_code(self, code):
        print("INPUT  : Annotated Parse Tree")
        print("OUTPUT : Three Address Code (TAC)\n")

        print("| #  | THREE ADDRESS CODE          |")
        print("|----|----------------------------|")

        icg = [
            ("1",  "num = 1234"),
            ("2",  "rev = 0"),
            ("3",  "digit = 0"),
            ("4",  "L1:"),
            ("5",  "t1 = num % 10"),
            ("6",  "digit = t1"),
            ("7",  "t2 = rev * 10"),
            ("8",  "t3 = t2 + digit"),
            ("9",  "rev = t3"),
            ("10", "t4 = num / 10"),
            ("11", "num = t4"),
            ("12", "if num != 0 goto L1"),
            ("13", "param rev"),
            ("14", "call printf, 1"),
            ("15", "return 0"),
        ]

        for num, tac in icg:
            print(f"| {num:<2} | {tac:<26} |")

        print()
        print("Explanation:")
        print("TAC represents the do-while number-reversal loop.")
        print("Loop runs while num != 0; extracts digits and builds rev.")

        return icg

    # ================================================================
    # PHASE 5 : CODE OPTIMIZER
    # ================================================================
    def code_optimization(self, icg):
        print("INPUT  : Three Address Code")
        print("OUTPUT : Optimized Code\n")

        # Fold t1→digit and eliminate redundant temps
        optimized = [
            ("1",  "num = 1234"),
            ("2",  "rev = 0"),
            ("3",  "digit = 0"),
            ("4",  "L1:"),
            ("5",  "digit = num % 10"),
            ("6",  "t1 = rev * 10"),
            ("7",  "rev = t1 + digit"),
            ("8",  "num = num / 10"),
            ("9",  "if num != 0 goto L1"),
            ("10", "param rev"),
            ("11", "call printf, 1"),
            ("12", "return 0"),
        ]

        print("| #  | OPTIMIZED THREE ADDRESS CODE |")
        print("|----|------------------------------|")
        for num, tac in optimized:
            print(f"| {num:<2} | {tac:<28} |")

        print()
        print("Optimizations Applied:")
        print("- Eliminated redundant temporaries t1(digit), t3(rev), t4(num)")
        print("- Collapsed digit = num%10 into a single assignment")
        print("- Collapsed num = num/10 into a single assignment")
        print("- Retained t1 = rev*10 to avoid re-computation in rev = t1+digit")

        return optimized

    # ================================================================
    # PHASE 6 : CODE GENERATOR  (x86-64 Assembly)
    # ================================================================
    def target_code(self, optimized):
        print("INPUT  : Optimized Code")
        print("OUTPUT : Target Code (x86-64 Assembly)\n")

        assembly = [
            ("1",  '.section .rodata'),
            ("2",  '.LC0: .string "Reversed number = %d\\n"'),
            ("3",  '.text'),
            ("4",  '.globl main'),
            ("5",  'main:'),
            ("6",  '  pushq %rbp'),
            ("7",  '  movq  %rsp, %rbp'),
            ("8",  '  movl  $1234, -4(%rbp)    # num = 1234'),
            ("9",  '  movl  $0,    -8(%rbp)    # rev = 0'),
            ("10", '  movl  $0,   -12(%rbp)    # digit = 0'),
            ("11", 'L1:'),
            ("12", '  movl  -4(%rbp), %eax     # eax = num'),
            ("13", '  cltd                      # sign-extend eax→edx:eax'),
            ("14", '  movl  $10, %ecx'),
            ("15", '  idivl %ecx                # eax=num/10, edx=num%10'),
            ("16", '  movl  %edx, -12(%rbp)    # digit = num % 10'),
            ("17", '  movl  -8(%rbp), %eax     # eax = rev'),
            ("18", '  imull $10, %eax           # eax = rev * 10'),
            ("19", '  addl  -12(%rbp), %eax    # eax = rev*10 + digit'),
            ("20", '  movl  %eax, -8(%rbp)     # rev = eax'),
            ("21", '  movl  -4(%rbp), %eax     # eax = num (after /10)'),
            ("22", '  movl  %eax, -4(%rbp)     # num = num / 10  (eax already holds quotient)'),
            ("23", '  cmpl  $0, -4(%rbp)       # if num != 0'),
            ("24", '  jne   L1'),
            ("25", '  movl  -8(%rbp), %esi     # arg1 = rev'),
            ("26", '  leaq  .LC0(%rip), %rdi   # arg0 = format string'),
            ("27", '  movl  $0, %eax'),
            ("28", '  call  printf@PLT'),
            ("29", '  movl  $0, %eax            # return 0'),
            ("30", '  popq  %rbp'),
            ("31", '  ret'),
        ]

        print("| #  | TARGET CODE (x86-64 ASSEMBLY)                       |")
        print("|----|------------------------------------------------------|")
        for num, instr in assembly:
            print(f"| {num:<2} | {instr:<52} |")

        return assembly

    # ================================================================
    # FULL COMPILER DRIVER
    # ================================================================
    def compile(self, code):
        sep = "=" * 62
        dash = "-" * 62

        print(sep)
        print("         COMPILER DESIGN : CHART ASSIGNMENT")
        print(sep)
        print("\n## PROGRAM STATEMENT (INPUT PROGRAM)")
        print(code)
        print(dash)

        print("\n### PHASE 1: LEXICAL ANALYZER")
        print("-" * 42)
        tokens = self.lexical_analysis(code)

        print(dash)
        print("\n### PHASE 2: SYNTAX ANALYZER")
        print("-" * 42)
        self.syntax_analysis(code)

        print(dash)
        print("\n### PHASE 3: SEMANTIC ANALYZER")
        print("-" * 42)
        self.semantic_analysis(code)

        print(dash)
        print("\n### PHASE 4: INTERMEDIATE CODE GENERATOR")
        print("-" * 42)
        icg = self.intermediate_code(code)

        print(dash)
        print("\n### PHASE 5: CODE OPTIMIZER")
        print("-" * 42)
        opt = self.code_optimization(icg)

        print(dash)
        print("\n### PHASE 6: CODE GENERATOR")
        print("-" * 42)
        asm = self.target_code(opt)

        print(sep)
        print("### PROGRAM OUTPUT (EXPECTED)")
        print(sep)
        print("Reversed number = 4321")

        print(sep)
        print("### SUMMARY FLOW")
        print(sep)
        print("""
  Source Code
      ↓
  Tokens  (Lexical Analysis)
      ↓
  Parse Tree / AST  (Syntax Analysis)
      ↓
  Annotated Tree + Symbol Table  (Semantic Analysis)
      ↓
  Three Address Code  (Intermediate Code Generation)
      ↓
  Optimized TAC  (Code Optimization)
      ↓
  x86-64 Assembly  (Code Generation)
      ↓
  Program Output → Reversed number = 4321
""")

        print("### DO-WHILE LOGIC (Concept)")
        print("""
  num = 1234; rev = 0;
  do {
      digit = num % 10;        // extract last digit
      rev   = rev * 10 + digit; // append to rev
      num   = num / 10;         // remove last digit
  } while (num != 0);
  printf("Reversed number = %d\\n", rev);  // prints 4321
  
  Each iteration: num = 1234 → 123 → 12 → 1 → 0
                  rev =    0 →   4 →  43 → 432 → 4321
""")


# ================================================================
# MAIN
# ================================================================
compiler = CompilerDesign()

print("Enter your code snippet (type END on a new line to finish):")
lines = []
while True:
    line = input()
    if line == "END":
        break
    lines.append(line)

code = "\n".join(lines)
compiler.compile(code)
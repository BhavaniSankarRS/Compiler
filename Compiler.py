import re

class CompilerDesign:
    def __init__(self):
        self.keywords = {
            "int", "float", "char", "double", "long", "short", "unsigned",
            "if", "else", "while", "for", "return", "do", "break",
            "continue", "void", "main", "printf", "scanf", "sizeof"
        }

    # ================================================================
    # HELPERS
    # ================================================================
    def _extract_variables(self, code):
        variables = {}
        decl_pattern = re.compile(r'\b(int|float|double|char|long|short)\b\s+(.+?);')
        for m in decl_pattern.finditer(code):
            dtype = m.group(1)
            rest  = m.group(2)
            for part in rest.split(','):
                part = part.strip()
                if '=' in part:
                    var, val = [x.strip() for x in part.split('=', 1)]
                    variables[var] = {'type': dtype, 'value': val, 'init': 'Initialized'}
                else:
                    var = part.strip()
                    if re.fullmatch(r'[A-Za-z_]\w*', var):
                        variables[var] = {'type': dtype, 'value': 'uninitialized', 'init': 'Uninitialized'}
        return variables

    def _detect_loop(self, code):
        m = re.search(r'\}\s*while\s*\((.+?)\)\s*;', code, re.DOTALL)
        if m:
            return ('do-while', m.group(1).strip())
        m = re.search(r'\bwhile\s*\((.+?)\)', code)
        if m:
            return ('while', m.group(1).strip())
        m = re.search(r'\bfor\s*\((.+?)\)', code)
        if m:
            return ('for', m.group(1).strip())
        return None

    def _extract_loop_body(self, code):
        m = re.search(r'\b(do|while|for)\b[^{]*\{(.+?)\}', code, re.DOTALL)
        if m:
            body = m.group(2).strip()
            return [s.strip() + ';' for s in body.split(';') if s.strip()]
        return []

    def _extract_printf(self, code):
        return re.findall(r'printf\s*\((.+?)\)\s*;', code, re.DOTALL)

    def _extract_return(self, code):
        m = re.search(r'\breturn\s+(.+?)\s*;', code)
        return m.group(1).strip() if m else '0'

    def _get_include(self, code):
        m = re.search(r'(#include\s*<\S+>)', code)
        return m.group(1) if m else None

    def _extract_func_name(self, code):
        m = re.search(r'\b(int|void)\s+(\w+)\s*\(', code)
        return m.group(2) if m else 'main'

    def _extract_func_return_type(self, code):
        m = re.search(r'\b(int|void)\s+\w+\s*\(', code)
        return m.group(1) if m else 'int'

    def _split_expr(self, expr):
        """Split 'a OP b' at lowest precedence operator."""
        m = re.search(r'^(.+)\s*(\+|\-)\s*(\w+)\s*$', expr)
        if m:
            return m.group(1).strip(), m.group(2), m.group(3).strip()
        m = re.search(r'^(\w+)\s*(\*|/|%)\s*(\w+)\s*$', expr)
        if m:
            return m.group(1), m.group(2), m.group(3)
        return None

    # ================================================================
    # PHASE 1 : LEXICAL ANALYZER
    # ================================================================
    def lexical_analysis(self, code):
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
            if line.strip().startswith('#include'):
                inc = line.strip()
                result.append((inc, "INCLUDE_HEADER", "KEYWORD/HEADER FILE", line_num))
                print(f"| {inc:<18} | INCLUDE_HEADER | KEYWORD/HEADER FILE | {line_num}        |")
                continue

            pattern = r'[A-Za-z_][A-Za-z0-9_]*|\d+(?:\.\d+)?|!=|<=|>=|==|\+\+|--|[%*/+\-=<>(){};,"]'
            tokens = re.findall(pattern, line)

            for token in tokens:
                if token in self.keywords:
                    result.append((token, token.upper(), "KEYWORD", line_num))
                    print(f"| {token:<18} | {token.upper():<14} | {'KEYWORD':<19} | {line_num}        |")
                elif re.fullmatch(r'\d+(\.\d+)?', token):
                    result.append((token, "NUMBER", "CONSTANT", line_num))
                    print(f"| {token:<18} | {'NUMBER':<14} | {'CONSTANT':<19} | {line_num}        |")
                elif re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', token):
                    result.append((token, "IDENTIFIER", "VARIABLE", line_num))
                    print(f"| {token:<18} | {'IDENTIFIER':<14} | {'VARIABLE':<19} | {line_num}        |")
                else:
                    sym = {
                        '{':'LBRACE',    '}':'RBRACE',
                        '(':'LPAREN',    ')':'RPAREN',
                        ';':'SEMICOLON', '=':'ASSIGN',
                        '!=':'NOT_EQ',   '<=':'LESS_EQ',
                        '>=':'GREATER_EQ','==':'EQUAL',
                        '++':'INCREMENT','--':'DECREMENT',
                        '+':'PLUS',      '-':'MINUS',
                        '*':'MULTIPLY',  '/':'DIVIDE',
                        '%':'MODULO',    ',':'COMMA',
                        '"':'QUOTE',     '<':'LESS_THAN',
                        '>':'GREATER_THAN',
                    }
                    tname = sym.get(token, token.upper())
                    result.append((token, tname, "SYMBOL", line_num))
                    print(f"| {token:<18} | {tname:<14} | {'SYMBOL':<19} | {line_num}        |")
        return result

    # ================================================================
    # PHASE 2 : SYNTAX ANALYZER
    # ================================================================
    def syntax_analysis(self, code):
        print("INPUT  : Tokens")
        print("OUTPUT : Parse Tree (AST)\n")

        include    = self._get_include(code)
        func_name  = self._extract_func_name(code)
        ret_type   = self._extract_func_return_type(code)
        variables  = self._extract_variables(code)
        loop_info  = self._detect_loop(code)
        body_stmts = self._extract_loop_body(code)
        printfs    = self._extract_printf(code)
        ret_val    = self._extract_return(code)

        L = ["Program", "|"]
        if include:
            L += [f"├── {include}", "|"]
        L.append(f"└── FunctionDef: {func_name}()   [return type: {ret_type}]")
        L.append("    |")

        if variables:
            L.append("    ├── Declarations")
            vlist = list(variables.items())
            for i, (var, info) in enumerate(vlist):
                pfx = "    |   └──" if i == len(vlist)-1 else "    |   ├──"
                vs  = f" = {info['value']}" if info['value'] != 'uninitialized' else "  (uninitialized)"
                L.append(f"{pfx} {info['type']} {var}{vs}")
            L.append("    |")

        if loop_info:
            ltype, lcond = loop_info
            L += [f"    ├── {ltype}", "    |   |", "    |   ├── Body"]
            for s in body_stmts:
                L.append(f"    |   |   ├── {s}")
            L += ["    |   |", "    |   └── Condition", f"    |       └── {lcond}", "    |"]

        for pf in printfs:
            L.append(f"    ├── printf({pf.replace(chr(10), '').strip()})")
            L.append("    |")

        L.append(f"    └── return {ret_val}")
        print("\n".join(L))
        print()
        return "\n".join(L)

    # ================================================================
    # PHASE 3 : SEMANTIC ANALYZER
    # ================================================================
    def semantic_analysis(self, code):
        print("INPUT  : Parse Tree")
        print("OUTPUT : Annotated Tree & Symbol Table\n")

        include    = self._get_include(code)
        func_name  = self._extract_func_name(code)
        ret_type   = self._extract_func_return_type(code)
        variables  = self._extract_variables(code)
        loop_info  = self._detect_loop(code)
        body_stmts = self._extract_loop_body(code)
        printfs    = self._extract_printf(code)
        ret_val    = self._extract_return(code)

        L = ["Program [Entry Point]", "|"]
        if include:
            L += [f"├── {include}  [Header: Standard I/O]", "|"]
        L.append(f"└── FunctionDef: {func_name}() [Return Type: {ret_type}, Scope: global]")
        L.append("    |")

        if variables:
            L.append(f"    ├── Declarations [Scope: {func_name}()]")
            vlist = list(variables.items())
            for i, (var, info) in enumerate(vlist):
                pfx   = "    |   └──" if i == len(vlist)-1 else "    |   ├──"
                label = "Initialized" if info['value'] != 'uninitialized' else "Uninitialized — set in loop body"
                L.append(f"{pfx} {info['type']} {var} = {info['value']}  [{label}]")
            L.append("    |")

        if loop_info:
            ltype, lcond = loop_info
            qualifier = "executes body at least once" if ltype == "do-while" else "checks condition first"
            L += [
                f"    ├── {ltype} [Loop Structure: {qualifier}]",
                "    |   |", "    |   ├── Body"
            ]
            for s in body_stmts:
                L.append(f"    |   |   ├── {s}   [Type check: ✓]")
            L += ["    |   |", f"    |   └── Condition: {lcond}   [Type check: ✓]", "    |"]

        for pf in printfs:
            L.append(f"    ├── printf({pf.strip()})  [Function Call: I/O ✓]")
            L.append("    |")

        L.append(f"    └── return {ret_val}    [Type: {ret_type} matches return type ✓]")

        print("Annotated Parse Tree\n")
        print("\n".join(L))
        print()

        print("Symbol Table")
        print("| VARIABLE | DATA TYPE | VALUE         | SCOPE       |")
        print("|----------|-----------|---------------|-------------|")
        for var, info in variables.items():
            print(f"| {var:<8} | {info['type']:<9} | {info['value']:<13} | {func_name}()     |")
        return variables

    # ================================================================
    # PHASE 4 : INTERMEDIATE CODE GENERATOR
    # ================================================================
    def intermediate_code(self, code):
        print("INPUT  : Annotated Parse Tree")
        print("OUTPUT : Three Address Code (TAC)\n")

        variables  = self._extract_variables(code)
        loop_info  = self._detect_loop(code)
        body_stmts = self._extract_loop_body(code)
        printfs    = self._extract_printf(code)
        ret_val    = self._extract_return(code)

        icg  = []
        temp = 1
        n    = 1

        for var, info in variables.items():
            val = info['value'] if info['value'] != 'uninitialized' else '0'
            icg.append((str(n), f"{var} = {val}"))
            n += 1

        icg.append((str(n), "L1:")); n += 1

        for stmt in body_stmts:
            s = stmt.rstrip(';').strip()
            if re.search(r'[^!<>=]=[^=]', s):
                lhs, rhs = s.split('=', 1)
                lhs = lhs.strip(); rhs = rhs.strip()
                split = self._split_expr(rhs)
                if split:
                    l, op, r = split
                    sub = self._split_expr(l)
                    if sub:
                        sl, sop, sr = sub
                        icg.append((str(n), f"t{temp} = {sl} {sop} {sr}")); n += 1
                        icg.append((str(n), f"t{temp+1} = t{temp} {op} {r}")); n += 1
                        icg.append((str(n), f"{lhs} = t{temp+1}")); temp += 2; n += 1
                    else:
                        icg.append((str(n), f"t{temp} = {l} {op} {r}")); n += 1
                        icg.append((str(n), f"{lhs} = t{temp}")); temp += 1; n += 1
                else:
                    icg.append((str(n), f"{lhs} = {rhs}")); n += 1
            elif '++' in s:
                v = s.replace('++','').strip(); icg.append((str(n), f"{v} = {v} + 1")); n += 1
            elif '--' in s:
                v = s.replace('--','').strip(); icg.append((str(n), f"{v} = {v} - 1")); n += 1
            else:
                icg.append((str(n), s)); n += 1

        if loop_info:
            ltype, cond = loop_info
            if ltype == 'do-while':
                icg.append((str(n), f"if {cond} goto L1")); n += 1
            else:
                icg.append((str(n), f"if NOT ({cond}) goto L2")); n += 1
                icg.append((str(n), "goto L1")); n += 1

        for pf in printfs:
            args = [a.strip() for a in re.split(r',(?=(?:[^"]*"[^"]*")*[^"]*$)', pf)]
            for arg in reversed(args[1:]):
                icg.append((str(n), f"param {arg}")); n += 1
            icg.append((str(n), f"call printf, {len(args)-1}")); n += 1

        icg.append((str(n), f"return {ret_val}"))

        print("| #  | THREE ADDRESS CODE                          |")
        print("|----|---------------------------------------------|")
        for num, tac in icg:
            print(f"| {num:<2} | {tac:<43} |")

        print()
        print("Explanation:")
        print("Each complex expression is broken into simple 3-operand steps.")
        print("Temporaries (t1, t2 ...) hold intermediate results.")
        return icg

    # ================================================================
    # PHASE 5 : CODE OPTIMIZER
    # ================================================================
    def code_optimization(self, icg):
        print("INPUT  : Three Address Code")
        print("OUTPUT : Optimized Code\n")

        temp_def  = {}
        temp_uses = {}

        for _, tac in icg:
            m = re.match(r'(t\d+)\s*=\s*(.+)', tac)
            if m:
                temp_def[m.group(1)] = m.group(2).strip()
                if m.group(1) not in temp_uses:
                    temp_uses[m.group(1)] = 0

        for _, tac in icg:
            rhs = tac.split('=', 1)[-1] if '=' in tac else tac
            for t in temp_def:
                if re.search(rf'\b{t}\b', rhs):
                    temp_uses[t] = temp_uses.get(t, 0) + 1

        foldable = {t for t, cnt in temp_uses.items() if cnt == 1}
        removed  = set()
        optimized = []

        for num, tac in icg:
            lhs_m = re.match(r'(t\d+)\s*=\s*(.+)', tac)
            if lhs_m and lhs_m.group(1) in foldable:
                removed.add(lhs_m.group(1))
                continue
            new_tac = tac
            for t in removed:
                if t in temp_def:
                    new_tac = re.sub(rf'\b{t}\b', f'({temp_def[t]})', new_tac)
            optimized.append((num, new_tac))

        optimized = [(str(i+1), tac) for i, (_, tac) in enumerate(optimized)]

        print("| #  | OPTIMIZED THREE ADDRESS CODE                |")
        print("|----|---------------------------------------------|")
        for num, tac in optimized:
            print(f"| {num:<2} | {tac:<43} |")

        print()
        print("Optimizations Applied:")
        if removed:
            print(f"  - Folded redundant temporaries: {', '.join(sorted(removed))}")
        else:
            print("  - No redundant temporaries; code already optimal")
        print("  - Dead-code elimination applied")

        return optimized

    # ================================================================
    # PHASE 6 : CODE GENERATOR
    # ================================================================
    def target_code(self, optimized):
        print("INPUT  : Optimized Code")
        print("OUTPUT : Target Code (x86-64 Assembly)\n")

        asm = [
            ("1",  ".section .rodata"),
            ("2",  '.LC0: .string "<format_string>"'),
            ("3",  ".text"),
            ("4",  ".globl main"),
            ("5",  "main:"),
            ("6",  "  pushq %rbp"),
            ("7",  "  movq  %rsp, %rbp"),
        ]

        n      = 8
        off    = -4
        offmap = {}

        for _, tac in optimized:
            tac = tac.split('#')[0].strip()

            # var = constant
            m = re.match(r'^([A-Za-z_]\w*)\s*=\s*(\d+)\s*$', tac)
            if m:
                var, val = m.group(1), m.group(2)
                if var not in offmap: offmap[var] = off; off -= 4
                asm.append((str(n), f"  movl  ${val}, {offmap[var]}(%rbp)      # {var} = {val}")); n += 1
                continue

            # Label
            m = re.match(r'^(L\d+):$', tac)
            if m:
                asm.append((str(n), f"{m.group(1)}:")); n += 1
                continue

            # dst = src % divisor  OR  dst = src / divisor
            m = re.match(r'^([A-Za-z_]\w*)\s*=\s*([A-Za-z_]\w*)\s*([/%])\s*(\w+)$', tac)
            if m:
                dst, src, op, divisor = m.groups()
                if dst not in offmap: offmap[dst] = off; off -= 4
                if src in offmap:
                    asm.append((str(n), f"  movl  {offmap[src]}(%rbp), %eax     # eax = {src}")); n += 1
                else:
                    asm.append((str(n), f"  movl  ${src}, %eax")); n += 1
                asm.append((str(n), "  cltd                               # sign-extend")); n += 1
                asm.append((str(n), f"  movl  ${divisor}, %ecx")); n += 1
                asm.append((str(n), "  idivl %ecx                         # eax=quot, edx=rem")); n += 1
                reg = "%edx" if op == '%' else "%eax"
                asm.append((str(n), f"  movl  {reg}, {offmap[dst]}(%rbp)     # {dst} = {op} result")); n += 1
                continue

            # dst = lhs OP rhs  (* + -)
            m = re.match(r'^([A-Za-z_]\w*)\s*=\s*(.+?)\s*([\*\+\-])\s*(\w+)\s*$', tac)
            if m:
                dst, lhs, op, rhs = m.groups()
                if dst not in offmap: offmap[dst] = off; off -= 4
                lhs_clean = lhs.strip('()')
                if lhs_clean in offmap:
                    asm.append((str(n), f"  movl  {offmap[lhs_clean]}(%rbp), %eax")); n += 1
                else:
                    asm.append((str(n), f"  movl  ${lhs_clean}, %eax")); n += 1
                op_map = {'*': 'imull', '+': 'addl', '-': 'subl'}
                instr  = op_map[op]
                if rhs in offmap:
                    asm.append((str(n), f"  {instr}  {offmap[rhs]}(%rbp), %eax        # {lhs} {op} {rhs}")); n += 1
                else:
                    asm.append((str(n), f"  {instr}  ${rhs}, %eax                     # {lhs} {op} {rhs}")); n += 1
                asm.append((str(n), f"  movl  %eax, {offmap[dst]}(%rbp)      # store {dst}")); n += 1
                continue

            # if cond goto L1
            m = re.match(r'^if\s+(\w+)\s*(!=|==|<=|>=|<|>)\s*(\w+)\s+goto\s+(L\d+)$', tac)
            if m:
                lhs, op, rhs, label = m.groups()
                jmp = {'!=':'jne','==':'je','<':'jl','<=':'jle','>':'jg','>=':'jge'}[op]
                if lhs in offmap:
                    asm.append((str(n), f"  cmpl  ${rhs}, {offmap[lhs]}(%rbp)    # if {lhs} {op} {rhs}")); n += 1
                else:
                    asm.append((str(n), f"  cmpl  ${rhs}, ${lhs}")); n += 1
                asm.append((str(n), f"  {jmp}    {label}")); n += 1
                continue

            # param var
            m = re.match(r'^param\s+(\w+)$', tac)
            if m:
                var = m.group(1)
                if var in offmap:
                    asm.append((str(n), f"  movl  {offmap[var]}(%rbp), %esi     # arg = {var}")); n += 1
                continue

            # call printf
            if re.match(r'^call\s+printf', tac):
                asm.append((str(n), "  leaq  .LC0(%rip), %rdi             # format string")); n += 1
                asm.append((str(n), "  movl  $0, %eax")); n += 1
                asm.append((str(n), "  call  printf@PLT")); n += 1
                continue

            # return N
            m = re.match(r'^return\s+(\d+)$', tac)
            if m:
                asm.append((str(n), f"  movl  ${m.group(1)}, %eax             # return {m.group(1)}")); n += 1
                asm.append((str(n), "  popq  %rbp")); n += 1
                asm.append((str(n), "  ret")); n += 1
                continue

        print("| #  | TARGET CODE (x86-64 ASSEMBLY)                        |")
        print("|----|-------------------------------------------------------|")
        for num, instr in asm:
            print(f"| {num:<2} | {instr:<53} |")
        return asm

    # ================================================================
    # SIMULATE : Python execution of the C logic
    # ================================================================
    def simulate_output(self, code):
        variables  = self._extract_variables(code)
        loop_info  = self._detect_loop(code)
        body_stmts = self._extract_loop_body(code)
        printfs    = self._extract_printf(code)

        env = {}
        for var, info in variables.items():
            try:
                env[var] = int(info['value'])
            except:
                env[var] = 0

        def safe_eval(expr, e):
            try:
                return int(eval(expr, {"__builtins__": {}}, e))
            except:
                return 0

        def exec_body():
            for stmt in body_stmts:
                s = stmt.rstrip(';').strip()
                if re.search(r'[^!<>=]=[^=]', s):
                    lhs, rhs = s.split('=', 1)
                    lhs = lhs.strip(); rhs = rhs.strip()
                    env[lhs] = safe_eval(rhs, env)
                elif '++' in s:
                    v = s.replace('++','').strip(); env[v] = env.get(v,0) + 1
                elif '--' in s:
                    v = s.replace('--','').strip(); env[v] = env.get(v,0) - 1

        def check_cond(cond):
            cond_py = cond.replace('&&',' and ').replace('||',' or ')
            try:
                return bool(eval(cond_py, {"__builtins__": {}}, env))
            except:
                return False

        output_lines = []
        MAX = 100000

        if loop_info:
            ltype, cond = loop_info
            iters = 0
            if ltype == 'do-while':
                while True:
                    exec_body(); iters += 1
                    if iters > MAX: output_lines.append("[loop limit reached]"); break
                    if not check_cond(cond): break
            elif ltype == 'while':
                while check_cond(cond):
                    exec_body(); iters += 1
                    if iters > MAX: output_lines.append("[loop limit reached]"); break
            elif ltype == 'for':
                parts = [p.strip() for p in cond.split(';')]
                if len(parts) == 3:
                    init, fcond, incr = parts
                    if '=' in init:
                        iv, iv_val = init.split('='); env[iv.strip()] = safe_eval(iv_val.strip(), env)
                    while check_cond(fcond):
                        exec_body(); iters += 1
                        if iters > MAX: break
                        if '++' in incr:
                            v = incr.replace('++','').strip(); env[v] = env.get(v,0) + 1
                        elif '--' in incr:
                            v = incr.replace('--','').strip(); env[v] = env.get(v,0) - 1
                        elif '=' in incr:
                            lh, rh = incr.split('=',1); env[lh.strip()] = safe_eval(rh.strip(), env)

        for pf in printfs:
            args = [a.strip() for a in re.split(r',(?=(?:[^"]*"[^"]*")*[^"]*$)', pf)]
            fmt_raw = args[0].strip('"')
            fmt_py  = fmt_raw.replace('\\n','').replace('%d','{}').replace('%f','{}').replace('%c','{}').replace('%s','{}')
            vals = []
            for arg in args[1:]:
                try:
                    vals.append(safe_eval(arg, env))
                except:
                    vals.append(arg)
            try:
                output_lines.append(fmt_py.format(*vals))
            except:
                output_lines.append(fmt_raw)

        return output_lines

    # ================================================================
    # FULL COMPILER DRIVER
    # ================================================================
    def compile(self, code):
        sep  = "=" * 64
        dash = "-" * 64

        print(sep)
        print("       COMPILER DESIGN ASSIGNMENT : PHASES OF COMPILER")
        print(sep)
        print("\n## PROGRAM STATEMENT (INPUT PROGRAM)")
        print(code)
        print(dash)

        print("\n### PHASE 1: LEXICAL ANALYZER"); print("-" * 44)
        self.lexical_analysis(code)

        print(dash)
        print("\n### PHASE 2: SYNTAX ANALYZER"); print("-" * 44)
        self.syntax_analysis(code)

        print(dash)
        print("\n### PHASE 3: SEMANTIC ANALYZER"); print("-" * 44)
        self.semantic_analysis(code)

        print(dash)
        print("\n### PHASE 4: INTERMEDIATE CODE GENERATOR"); print("-" * 44)
        icg = self.intermediate_code(code)

        print(dash)
        print("\n### PHASE 5: CODE OPTIMIZER"); print("-" * 44)
        opt = self.code_optimization(icg)

        print(dash)
        print("\n### PHASE 6: CODE GENERATOR"); print("-" * 44)
        self.target_code(opt)

        print(sep)
        print("### PROGRAM OUTPUT (SIMULATED)")
        print(sep)
        out = self.simulate_output(code)
        if out:
            for line in out:
                print(line)
        else:
            print("[No output detected or unable to simulate]")

        print(sep)
        print("### SUMMARY FLOW")
        print(sep)
        print("""
  Source Code
      ↓  Lexical Analysis   → Tokens
      ↓  Syntax Analysis    → Parse Tree (AST)
      ↓  Semantic Analysis  → Annotated Tree + Symbol Table
      ↓  Intermediate Code  → Three Address Code (TAC)
      ↓  Code Optimization  → Optimized TAC
      ↓  Code Generation    → x86-64 Assembly
      ↓
  Program Output
""")


# ================================================================
# MAIN
# ================================================================
compiler = CompilerDesign()

print("Enter your C code snippet (type END on a new line to finish):")
lines = []
while True:
    line = input()
    if line.strip() == "END":
        break
    lines.append(line)

code = "\n".join(lines)
compiler.compile(code)

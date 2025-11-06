# Supported keywords:
#   var x = 10
#   define add(a, b) => a + b
#   say(add(x, 5))
#   when x > 5 => say("big") otherwise => say("small")
# research more about the codes below for ddetails
# 


import re
import io

class Interpreter:
    def __init__(self):
        self.context = {}

    # Expression Evaluator 
    def eval_expr(self, expr, ctx):
        expr = expr.strip()
        # Inline conditional: when cond => val otherwise => val
        m = re.match(r'when (.+?) => (.+?) otherwise => (.+)', expr)
        if m:
            cond, true_expr, false_expr = m.groups()
            expr = f"({true_expr}) if ({cond}) else ({false_expr})"

        try:
            return eval(expr, {}, ctx)
        except Exception:
            return expr

    # Function Creator (supports closure + recursion)
    def make_func(self, args, body, outer_ctx, name=None):
        """
        Creates callable function objects supporting closures and recursion.
        """
        def f(*passed_args):
            local_ctx = dict(zip(args, passed_args))
            combined_ctx = {**outer_ctx, **self.context, **local_ctx}

            if name:
                combined_ctx[name] = f

            body_strip = body.strip()

            # Nested function literal (closure)
            nested_match = re.match(r'define\s*\((.*?)\)\s*=>\s*(.+)', body_strip)
            if nested_match:
                inner_args_str, inner_body = nested_match.groups()
                inner_args = [a.strip() for a in inner_args_str.split(',') if a.strip()]
                return self.make_func(inner_args, inner_body, combined_ctx)

            try:
                return eval(body_strip, {}, combined_ctx)
            except Exception:
                return self.eval_expr(body_strip, combined_ctx)

        return f

    #  Line Parser
    def parse_line(self, line, output_buffer=None):
        line = line.strip()
        if not line or line.startswith("#"):
            return None

        # SAY statement -> use say here not print
        if line.startswith("say(") and (line.endswith(")") or line.endswith("/)")):
            add_space = line.endswith("/)")
            expr = line[4:-2].strip() if add_space else line[4:-1].strip()

            # Interpolation {var}
            expr = re.sub(
                r'{(\w+)}',
                lambda m: str(self.context.get(m.group(1), m.group(0))),
                expr
            )

            try:
                value = self.eval_expr(expr, self.context)
            except Exception:
                value = expr

            if output_buffer and str(value).strip():
                output_buffer.write(str(value))
                if add_space:
                    output_buffer.write(" ")
            return None

        # VARIABLE DECLARATION: var x = 
        if line.startswith("var "):
            m = re.match(r'var (\w+)\s*=\s*(.+)', line)
            if m:
                var, expr = m.groups()
                expr = expr.strip()

                # Function literal
                func_def = re.match(r'define\s*\((.*?)\)\s*=>\s*(.+)', expr)
                if func_def:
                    args_str, body = func_def.groups()
                    args = [a.strip() for a in args_str.split(',') if a.strip()]
                    self.context[var] = self.make_func(args, body, dict(self.context))
                    return None

                # Function call assigned to variable
                func_call = re.match(r'(\w+)\((.*?)\)', expr)
                if func_call:
                    func_name, args_str = func_call.groups()
                    func_obj = self.context.get(func_name)
                    if callable(func_obj):
                        args_list = [
                            self.eval_expr(a.strip(), self.context)
                            for a in args_str.split(',') if a.strip()
                        ]
                        self.context[var] = func_obj(*args_list)
                        return None

                # Normal variable
                try:
                    self.context[var] = self.eval_expr(expr, self.context)
                except Exception:
                    self.context[var] = expr
            return None

        # FUNCTION DEFINITION: define name(a,b) => body
        m = re.match(r'define (\w+)\((.*?)\)\s*=>\s*(.+)', line)
        if m:
            name, args_str, body = m.groups()
            args = [a.strip() for a in args_str.split(',') if a.strip()]
            self.context[name] = self.make_func(args, body, dict(self.context), name)
            return None

        # FUNCTION CALL
        func_call = re.match(r'(\w+)\((.*?)\)', line)
        if func_call:
            name, args_str = func_call.groups()
            func_obj = self.context.get(name)
            if callable(func_obj):
                args_list = [
                    self.eval_expr(a.strip(), self.context)
                    for a in args_str.split(',') if a.strip()
                ]
                result = func_obj(*args_list)
                if result is not None and output_buffer:
                    output_buffer.write(str(result))
                return result

        return None

    # Run code
    def run(self, code):
        code = code.strip()
        if not code:
            return ""

        lines = code.split("\n")
        output_buffer = io.StringIO()
        i = 0

        while i < len(lines):
            line = lines[i].strip()

            # WHEN ... OTHERWISE BLOCK
            if line.startswith("when "):
                cond_match = re.match(r'when (.+)', line)
                if not cond_match:
                    i += 1
                    continue
                condition = cond_match.group(1).strip()

                try:
                    cond_result = eval(condition, {}, self.context)
                except Exception:
                    cond_result = False

                true_block, false_block = [], []
                i += 1

                while i < len(lines):
                    curr = lines[i].strip()
                    if curr.startswith("otherwise:"):
                        i += 1
                        break
                    if curr:
                        true_block.append(curr)
                    i += 1

                while i < len(lines):
                    curr = lines[i].strip()
                    if not curr or curr.startswith(("when ", "var ", "define ")):
                        i -= 1
                        break
                    false_block.append(curr)
                    i += 1

                block_to_run = true_block if cond_result else false_block
                for stmt in block_to_run:
                    self.parse_line(stmt, output_buffer)

            else:
                self.parse_line(line, output_buffer)

            i += 1

        return output_buffer.getvalue().strip()

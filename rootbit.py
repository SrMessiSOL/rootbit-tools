#!/usr/bin/env python3
import argparse
from pathlib import Path
from rb.codec import MAGIC
from rb import __version__, ir
from rb.compiler import Compiler
from rb.language import Program
from rb.profile import analyze, enforce_budget
import json
from rb import legacy, project, registry, client
import sys

def main():
    if sys.argv[1:2] == ["pkg"]:
        from rb.packages import run
        return run(sys.argv[2:])
    if sys.argv[1:2] == ["quickstart"]:
        from rb.quickstart import run
        return run(sys.argv[2:])

    if sys.argv[1:2] == ["diagnose"]:
        from rb.diagnostics import diagnose
        parser = argparse.ArgumentParser(prog="rootbit diagnose")
        parser.add_argument("path", type=Path)
        issue = diagnose(parser.parse_args(sys.argv[2:]).path)
        print(json.dumps([] if issue is None else [issue]))
        raise SystemExit(int(issue is not None))
    if sys.argv[1:2]==["claim"]:
        from rb.activity import claim
        return claim(sys.argv[2:])
    if sys.argv[1:2]==["activity"]:
        from rb.activity import main as activity
        return activity(sys.argv[2:])
    if sys.argv[1:2] and sys.argv[1] in ("inspect","scan","index"):
        from rb.observatory import main as observe
        return observe(sys.argv[1:])
    if sys.argv[1:2] and sys.argv[1] in ("fmt","lint"):
        from rb.style import run
        raise SystemExit(run(sys.argv[1:]))
    if sys.argv[1:]==["lsp"]:
        from rb.lsp import serve
        return serve()
    if sys.argv[1:]==["play"]:
        from rb.play import serve
        return serve()
    if sys.argv[1:2] and sys.argv[1] in ("test","debug","trace","template","restore","devnet","audit-deps"):
        from rb.dev import run
        try:return run(sys.argv[1:])
        except (ValueError,OSError,KeyError,TypeError,IndexError) as exc:raise SystemExit(str(exc))
    if sys.argv[1:] == ["verify-wide"]:
        try:
            from rb.wideproof import prove
        except ModuleNotFoundError as exc:
            if exc.name != "z3":
                raise
            raise SystemExit("verify-wide requires z3-solver==4.13.4.0") from exc
        print(json.dumps(prove(),indent=2))
        return
    commands=("verify","doctor","packages","install","new","add","remove","deps","build","check")
    cmd=sys.argv[1] if len(sys.argv)>1 and sys.argv[1] in commands else None
    parser = argparse.ArgumentParser(description=f"Rootbit {__version__} direct sBPFv3 compiler. Commands: pkg (--help for package management), quickstart DIR [--json], activity, claim, inspect, scan, index, fmt [--check], lint [--json], doctor, play, lsp, test [SOURCE CASES], debug, trace, template, devnet, restore, audit-deps, verify [FILE], verify-wide, packages, install NAME@VERSION, new DIR, add LIB.root, remove NAME, deps, build [FILE], check [FILE]")
    parser.add_argument("--version", action="version",version=f"Rootbit {__version__}")
    parser.add_argument("src", type=Path, nargs="?" if cmd in ("build","check","deps","packages","doctor","verify") else None,default=Path("src/main.root"))
    parser.add_argument("--compact-errors",action="store_true",help="merge built-in failure codes into status 1")
    parser.add_argument("--fast-returns",action=argparse.BooleanOptionalAction,default=None,help="inline success exits in optimized fixed-layout arithmetic programs with wide helpers")
    parser.add_argument("--live-alloc", action="store_true", help="reuse live registers in optimized compact builds")
    parser.add_argument("--pair-ratios",action="store_true",help="enable paired ratio lowering with live allocation and compact errors")
    parser.add_argument("--adaptive",action="store_true",help="enable cost-directed dispatch and paired ratios")
    parser.add_argument("--global-alloc", action="store_true", help="enable adaptive lowering and global register reuse")
    parser.add_argument("--tuned",action="store_true",help="enable global allocation, selective loads and narrow arithmetic")
    parser.add_argument("--precision",action="store_true",help="specialize exact wide arithmetic on bounded operands")
    parser.add_argument("--compact-wide",action="store_true",help="optimize wide divisions and register lifetimes")
    parser.add_argument("--bounded-ratios",action="store_true",help="prove and specialize bounded strict proportional prices")
    parser.add_argument("--finance-next",action="store_true",help="experimental verified finance specialization")
    parser.add_argument("--digits37",action="store_true",help="use radix-65536 wide division")
    parser.add_argument("--finance37",action="store_true",help="compact financial kernel with shared division")
    parser.add_argument("--suffix37",action="store_true",help="opt in to shared finance37 success tails")
    parser.add_argument("--goal37", choices=("mean","worst","size","balanced"), help="select a measured full.root profile")
    parser.add_argument("--max-elf37", type=int)
    parser.add_argument("--max-observed-cu37", type=int)
    parser.add_argument("--compact37",action="store_true",help="compact bounded finance37 lowering")
    parser.add_argument("--lean37",action="store_true",help="experimental smaller compact37 finance kernel")
    parser.add_argument("--speed37",action="store_true",help="compact37 with power and fee optimizations only")
    parser.add_argument("--balanced37",action="store_true",help="share finance37 tails and normalize wide ratios")
    parser.add_argument("--finance38",action="store_true",help="compact paired financial quotients with standard entry checks")
    parser.add_argument("--finance39",action="store_true",help="verified compact financial profile (requires Z3)")
    from rb.profiles40 import ALL as finance_profiles, SEARCH
    parser.add_argument("--finance40", choices=finance_profiles+SEARCH+('grid-15p','grid-d5w','range40','flow40','native40','blocks40','claim40','claim-only40','reuse40','bands40','balanced-bands40','compact44'), metavar='PROFILE', help="4.0 ratio backend for the finance suite (requires Z3)")
    parser.add_argument("--bounded37",action="store_true",help="range-checked shared finance37 lowering")
    parser.add_argument("--shared37",action="store_true",help="share the compact finance37 short quotient")
    parser.add_argument("--zero-entry37",action="store_true",help="experimental finance37 only, requires zeroed r0 at invocation")
    parser.add_argument("--finance-compact",action="store_true",help="experimental fixed-layout v3.6 finance pass")
    parser.add_argument("--finance-trim",action="store_true",help="experimental compact finance specialization")
    parser.add_argument("--finance-opt",action="store_true",help="experimental specialization for the certified finance layout")
    parser.add_argument("--dense",action="store_true",help="experimental v3.6 shared tails and wide arithmetic (implies --inline-power)")
    parser.add_argument("--inline-power",action="store_true",help="experimental v3.6 inline fixed-point accumulator (implies --range-opt)")
    parser.add_argument("--range-opt",action="store_true",help="experimental spill promotion for fused builds")
    parser.add_argument("--fused",action="store_true",help="use quotient scaling and fused register allocation")
    parser.add_argument("--ratio40",action="store_true",help="optimize bounded literal ratios and normalized division")
    parser.add_argument("--no-specialize",action="store_true",help="disable bounded ratio and dispatch specializations")
    parser.add_argument("--short-power",action=argparse.BooleanOptionalAction,default=None,help="exit scaled powers when the remaining factor rounds to zero")
    parser.add_argument("--equivalence",action="store_true",help="prove linked scalar branches and settlement kernels before and after late optimization")
    parser.add_argument("--cpi-spec",type=Path,help="pin custom CPI interface for verification")
    parser.add_argument("--against",type=Path,help="require an exact match with a rebuilt ELF during verify")
    parser.add_argument("--registry",default="builtin",help="builtin, local catalog directory or HTTPS URL")
    parser.add_argument("--sha256",help="trusted digest for an exact package")
    parser.add_argument("--budget-bytes",type=int,help="reject a linked ELF larger than this byte limit")
    parser.add_argument("--budget-cu", type=int, help="reject if modeled local instructions plus external allowance exceed this limit")
    parser.add_argument("--external-cu", type=int, help="assumed total syscall and CPI cost, including retries")
    parser.add_argument("--no-opt", action="store_true", help="use the 0.5 code generator")
    parser.add_argument("-o", type=Path)
    parser.add_argument("--emit", choices=["so","rbb","asm","bits","json","md","idl","mjs","ts","rs"], default="so")
    parser.add_argument("--source-map",action="store_true",help="write an adjacent .map.json for a source ELF")
    parser.add_argument("--manifest",action="store_true",help="write an adjacent .manifest.json during ELF build")
    parser.add_argument("--program",help="compare a verified rebuild with a deployed program")
    parser.add_argument("--network",choices=("mainnet-beta","devnet"))
    parser.add_argument("--locked", action="store_true",
                        help="check every locked dependency before build or check")
    args = parser.parse_args(sys.argv[2:] if cmd else sys.argv[1:])
    if args.locked and cmd not in ("build", "check"):
        parser.error("--locked requires build, check or test")
    if args.ratio40 and args.finance40:
        parser.error("choose --ratio40 or --finance40")
    if args.source_map and (cmd!="build" or args.emit!="so" or args.src.suffix!=".root"):
        parser.error("--source-map needs build of a .root file to ELF")
    if args.manifest and (cmd!="build" or args.emit!="so"):
        parser.error("--manifest needs build --emit so")
    if (args.program is not None or args.network) and not (cmd=="verify" and args.program and args.network):
        parser.error("use verify --program ID --network NETWORK")
    if args.finance40:
        args.finance39 = True
    if args.finance39:
        args.finance38 = True
    if args.finance38:
        args.balanced37 = args.finance37 = args.compact_errors = True
    if sum((args.speed37,args.lean37,args.balanced37)) > 1:
        parser.error("choose one of --speed37, --lean37 or --balanced37")
    args.compact37 |= args.lean37 or args.speed37 or args.balanced37
    try:
        profile = None
        if args.goal37:
            from rb.goals37 import choose
            if (cmd not in (None,"build") or args.emit != "so" or args.no_opt or
                args.zero_entry37 or args.compact37 or args.bounded37 or args.shared37 or args.suffix37 or args.digits37):
                raise ValueError("goal37 needs an optimized ELF build without manual profile overrides")
            profile = choose(args.goal37,args.max_elf37,args.max_observed_cu37)
            args.finance37 = args.compact_errors = True
            args.shared37 = profile.name == "shared"
            args.suffix37 = profile.name == "suffix"
        elif args.max_elf37 is not None or args.max_observed_cu37 is not None:
            raise ValueError("profile budgets require --goal37")
        if args.cpi_spec and (cmd!="verify" or args.equivalence):raise ValueError("custom CPI specs require IR verify")
        if args.equivalence and (cmd!="verify" or args.no_opt):raise ValueError("--equivalence needs optimized verify")
        if args.against and cmd!="verify":raise ValueError("--against requires verify")
        p = args.src
        base=Path.cwd()
        if args.locked:
            project.check_lock(base, source=p)
        if cmd=="doctor":
            from importlib.util import find_spec
            result = dict(compiler=__version__, python=sys.version.split()[0],
                          verifier_available=find_spec("z3") is not None)
            if (base/project.MANIFEST).exists():
                result["dependencies"]=project.check_lock(base)
                project.source(p)
                result["source"]=str(p)
            print(json.dumps(result,indent=2))
            return
        if cmd=="packages":
            print(json.dumps(registry.index(args.registry),indent=2))
            return
        if cmd=="install":return registry.install(base,args.registry,str(p),args.sha256)
        if cmd=="new":return project.create(p)
        if cmd=="add":return project.change(base,source=p)
        if cmd=="remove":return project.change(base,remove=str(p))
        if cmd=="deps":
            print(json.dumps(project.lock(base),indent=2))
            return
        if cmd=="build" and args.o is None:
            args.o=project.local(base,'build/'+p.stem+'.'+args.emit)
            args.o.parent.mkdir(exist_ok=True)
        out = args.o or p.with_suffix("." + args.emit)
        if out.resolve() == p.resolve():
            raise ValueError("choose a different output")
        metadata={}
        if p.suffix == ".rbb":
            blob = p.read_bytes()
        elif p.suffix == ".bits":
            blob = legacy.parse_bits(p.read_text())
        else:
            origins = [] if args.source_map else None
            raw = project.read(p)
            text = project.source(p,text=raw.decode(),origins=origins)
            first = next(legacy.lines(text), (0, [""]))[1][0]
            if args.source_map and first != "program":
                raise ValueError("source map requires a Rootbit program")
            blob = ir.encode(text,metadata,origins) if first == "program" else legacy.assemble(text)
        if blob.startswith((MAGIC,ir.MAGIC)):
            compiler = Compiler(Program(blob), not args.no_opt)
            compiler.compact_errors=args.compact_errors
            if args.fast_returns is not None:compiler.fast_returns=args.fast_returns
            if args.no_specialize:compiler.specialize=False
            compiler.ratio40=args.ratio40
            compiler.bounded_ratios=args.bounded_ratios
            if args.zero_entry37 and not args.finance37:raise ValueError("zero-entry37 requires finance37")
            if args.digits37 and (args.finance_opt or args.finance_next or args.finance_trim or args.finance_compact or args.finance37):raise ValueError("digits37 needs generic lowering")
            compiler.zero_entry37=args.zero_entry37
            compiler.compact37=args.compact37
            compiler.lean37=args.lean37
            compiler.speed37=args.speed37
            compiler.balanced37=args.balanced37
            compiler.finance38=args.finance38
            compiler.finance39=args.finance39
            compiler.finance40=args.finance40
            args.bounded37 |= args.compact37
            compiler.bounded37=args.bounded37
            args.shared37 |= args.bounded37
            compiler.shared37=args.shared37
            args.suffix37 |= args.shared37
            if args.suffix37 and (not args.finance37 or args.zero_entry37):
                raise ValueError("suffix37 requires finance37 with standard entry")
            compiler.suffix37=args.suffix37
            compiler.finance37=args.finance37
            compiler.digits37=args.digits37
            args.finance_compact |= args.finance37
            compiler.finance_compact=args.finance_compact
            args.finance_trim |= args.finance_compact
            compiler.finance_trim=args.finance_trim
            args.finance_next |= args.finance_trim
            compiler.finance_next=args.finance_next
            args.finance_opt |= args.finance_next
            if args.finance_opt and args.dense:raise ValueError("choose one finance profile")
            compiler.finance_opt=args.finance_opt
            args.inline_power |= args.finance_opt
            compiler.dense=args.dense
            args.inline_power |= args.dense
            compiler.inline_power=args.inline_power
            args.range_opt |= args.inline_power
            compiler.range_opt=args.range_opt
            args.fused |= args.range_opt
            compiler.fused=args.fused
            args.compact_wide |= args.fused
            compiler.compact_wide=args.compact_wide
            args.precision |= args.compact_wide
            compiler.precision=args.precision
            args.tuned |= args.precision
            compiler.tuned=args.tuned
            args.global_alloc |= args.tuned
            compiler.global_alloc=args.global_alloc
            args.adaptive |= args.global_alloc
            compiler.adaptive=args.adaptive
            args.pair_ratios |= args.adaptive
            compiler.live_alloc=args.live_alloc or args.pair_ratios
            compiler.paired=args.pair_ratios
            if args.pair_ratios and (not compiler.compact_errors or not compiler.fast_returns or not compiler.specialize or args.no_opt):
                raise ValueError("--pair-ratios needs optimized compact errors, specialization and fast returns")
            if args.short_power is not None:compiler.short_power=args.short_power
            if args.cpi_spec:compiler.p.cpi_spec=json.loads(args.cpi_spec.read_text())
            elf, asm = compiler.build(verify_all=cmd=="verify")
            if profile:
                profile.validate(elf)
                print("Measured profile", profile.name, file=sys.stderr)
        else:
            if args.emit in ("json","md","idl","mjs","ts","rs"):
                raise ValueError("this output requires a modern Rootbit program")
            elf = legacy.compile_program(blob)
            asm = "\n".join(legacy.listing(elf))
        if args.budget_bytes is not None and len(elf)>args.budget_bytes:
            raise ValueError(f"ELF size {len(elf)} exceeds budget of {args.budget_bytes} bytes")
        if args.external_cu is not None and args.budget_cu is None:
            raise ValueError("--external-cu requires --budget-cu")
        if args.budget_cu is not None:
            if not blob.startswith((MAGIC,ir.MAGIC)):
                raise ValueError("budget checks require a modern Rootbit program")
            total = enforce_budget(compiler,args.budget_cu,args.external_cu)
            print(f"Modeled CU {total}/{args.budget_cu} including {args.external_cu or 0} assumed external CU",file=sys.stderr)
        if cmd=="verify":
            if not blob.startswith(ir.MAGIC) or not compiler.verification:
                raise ValueError("verify requires binary IR and verification properties")
            import hashlib
            report=dict(compiler.verification,ir_sha256=hashlib.sha256(blob).hexdigest(),
                        elf_sha256=hashlib.sha256(elf).hexdigest(),profile=analyze(compiler))
            if args.program:
                from rb.observatory import compare
                report["deployment"]=compare(args.network,args.program,elf)
            if args.against:
                if args.against.read_bytes()!=elf:raise ValueError("ELF differs from verified rebuild")
                report["identical_rebuild"]=True
            if args.equivalence:
                from rb.equiv import compare
                report["equivalence"]=compare(blob,compiler,elf)
            result=json.dumps(report,indent=2)+"\n"
            if args.o:
                if args.against and args.against.resolve()==args.o.resolve():
                    raise ValueError("cannot overwrite comparison ELF")
                args.o.write_text(result)
            else:print(result,end="")
            return
        if args.emit in ("md","idl","mjs","ts","rs"):
            abi = client.interface(compiler.p,metadata)
            if args.emit=="md":
                from rb.docgen import markdown
                result = markdown(abi).encode()
            elif args.emit=="mjs":
                result = client.sdk(abi).encode()
            elif args.emit in ("ts","rs"):
                result = client.typed(abi,args.emit=="rs").encode()
            else:
                result = (json.dumps(abi,indent=2)+"\n").encode()
        elif args.emit=="json":
            result = (json.dumps(analyze(compiler),indent=2)+"\n").encode()
        else:
            result = {"so":elf,"rbb":blob,"asm":asm.encode(),
                      "bits":" ".join(format(b,"08b") for b in blob).encode()}[args.emit]
        if cmd=="check":
            print(f"{p} OK")
            return
        if args.manifest:
            from rb.observatory import manifest, digest
            target = out.with_name(out.name+".manifest.json")
            if target.is_symlink() or target.resolve()==p.resolve():
                raise ValueError("unsafe manifest destination")
            report = manifest(blob,result,sys.argv[1:])
            report["sourceSha256"] = digest(p.read_bytes())
            target.write_text(json.dumps(report,indent=2)+"\n")
        if args.source_map:
            from rb.sourcemap import sidecar
            target = out.with_name(out.name+".map.json")
            if target.is_symlink() or target.resolve()==p.resolve() or target.resolve()==out.resolve():
                raise ValueError("unsafe source map destination")
            report = sidecar(p,raw,result,compiler,origins)
            target.write_text(json.dumps(report,indent=2)+"\n")
        out.write_bytes(result)
        print(out, len(result), "bytes")
    except (OSError, ValueError, RecursionError, SyntaxError, IndexError, TypeError, AttributeError) as exc:
        if cmd=="verify":
            print(json.dumps(getattr(exc,"result",dict(status="inconclusive",reason=str(exc))),indent=2))
            raise SystemExit(1)
        parser.error(str(exc))

if __name__ == "__main__":
    main()

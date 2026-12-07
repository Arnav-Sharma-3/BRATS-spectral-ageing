"""Safe subprocess adapter for original BRATS fitintegrated."""
from __future__ import annotations
import fcntl, math, os, re, shutil, subprocess, tempfile, uuid
from pathlib import Path
from typing import Any

BRATS_REPOSITORY = "https://github.com/JeremyHarwood/BRATS.git"
BRATS_COMMIT = "ac753ddb44e5fa4635294e7c840f8d1b97e587d0"
BUILD_ROOT = Path(os.environ.get("BRATS_BUILD_ROOT", Path.home() / ".cache" / "brats-spectral-ageing"))
DEFAULT_TIMEOUT = int(os.environ.get("BRATS_TIMEOUT_SECONDS", "600"))

class BratsError(RuntimeError):
    """BRATS execution or output validation failed."""

class BratsBuildError(BratsError):
    """The original BRATS source could not be built."""

def _run(command: list[str], cwd: Path | None = None, timeout: int = 900) -> str:
    p = subprocess.run(command, cwd=str(cwd) if cwd else None, text=True,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       timeout=timeout, check=False)
    if p.returncode:
        raise BratsBuildError(f"Command failed: {' '.join(command)}\n{p.stdout[-12000:]}")
    return p.stdout

def ensure_brats(executable: str = "") -> Path:
    candidate = executable.strip() or os.environ.get("BRATS_EXECUTABLE", "")
    if candidate:
        path = Path(candidate).expanduser().resolve()
        if not path.is_file() or not os.access(path, os.X_OK):
            raise BratsError(f"BRATS executable is missing or not executable: {path}")
        return path
    installed = shutil.which("brats")
    if installed:
        return Path(installed).resolve()

    BUILD_ROOT.mkdir(parents=True, exist_ok=True)
    with (BUILD_ROOT / "build.lock").open("w") as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        binary = BUILD_ROOT / "install" / "brats"
        if binary.is_file() and os.access(binary, os.X_OK):
            return binary
        source = BUILD_ROOT / "source"
        if not (source / ".git").exists():
            if source.exists():
                shutil.rmtree(source)
            _run(["git", "clone", "--filter=blob:none", BRATS_REPOSITORY, str(source)], timeout=300)
        _run(["git", "fetch", "--depth", "1", "origin", BRATS_COMMIT], cwd=source)
        _run(["git", "checkout", "--detach", BRATS_COMMIT], cwd=source)
        main_c = source / "brats" / "main.c"
        text = main_c.read_text(encoding="utf-8").replace(
            "#include <funtools.h>", "#include <funtools/funtools.h>")
        main_c.write_text(text, encoding="utf-8")
        install = BUILD_ROOT / "install"
        install.mkdir(parents=True, exist_ok=True)
        lib = "/usr/lib/x86_64-linux-gnu"
        pgplot = os.environ.get("PGPLOT_LIB", "/usr/lib/pgplot5")
        x11_lib = os.environ.get("X11_LIB", "/usr/lib/x86_64-linux-gnu")
        # Keep FUNTOOLS pointed at the system include root: upstream's source
        # includes <funtools/funtools.h> after the compatibility patch.
        log = _run([
            "make", "brats", f"INSTALLFROM={source / 'brats'}/",
            f"INSTALLTO={install}", f"PGPLOT={pgplot}",
            f"LIBS={x11_lib}", "INCLUDE=/usr/include",
            f"X11LIBS={x11_lib}", "FUNTOOLS=/usr/include",
        ], cwd=source / "brats", timeout=900)
        if not binary.is_file():
            raise BratsBuildError("BRATS build produced no executable.\n" + log[-12000:])
        binary.chmod(0o755)
        return binary

def _validated_rows(configuration: dict[str, Any]) -> list[tuple[float, float, float]]:
    spectrum = configuration.get("spectrum")
    if not isinstance(spectrum, list) or not 3 <= len(spectrum) <= 40:
        raise ValueError("BRATS fitintegrated requires between 3 and 40 data points.")
    rows = []
    for i, point in enumerate(spectrum, 1):
        try:
            row = tuple(float(point[k]) for k in ("frequency_Hz", "flux_Jy", "error_Jy"))
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"Invalid spectrum row {i}.") from exc
        if not all(math.isfinite(x) and x > 0 for x in row):
            raise ValueError(f"Spectrum row {i}: all values must be finite and positive.")
        rows.append(row)
    rows.sort(key=lambda x: x[0])
    if len({r[0] for r in rows}) != len(rows):
        raise ValueError("Frequencies must be unique.")
    return rows

def _value(cfg: dict[str, Any], key: str, lo: float, hi: float) -> float:
    try:
        value = float(cfg[key])
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError(f"Invalid or missing parameter: {key}") from exc
    if not math.isfinite(value) or not lo <= value <= hi:
        raise ValueError(f"{key} must be in [{lo}, {hi}].")
    return value

def _parse_statistics(log: str) -> dict[str, Any]:
    stats: dict[str, Any] = {}
    for key, pattern in {
        "sum_chi_squared": r"Sum of X\^2\s+([0-9.eE+-]+)",
        "average_chi_squared": r"Average X\^2\s+([0-9.eE+-]+)",
    }.items():
        m = re.search(pattern, log, re.I)
        if m:
            stats[key] = float(m.group(1))
    m = re.search(r"Average Reduced X\^2\s+([0-9.eE+-]+)\s+for\s+(\d+)\s+degrees of freedom", log, re.I)
    if m:
        stats["reduced_chi_squared"] = float(m.group(1))
        stats["degrees_of_freedom"] = int(m.group(2))
    m = re.search(r"Minimum Age:\s*([0-9.eE+-]+)\s*\+([0-9.eE+-]+)\s*-([0-9.eE+-]+)\s*Megayears", log, re.I)
    if m:
        stats["best_age_myr"] = float(m.group(1))
        stats["age_upper_error_myr"] = float(m.group(2))
        stats["age_lower_error_myr"] = float(m.group(3))
    if "best_age_myr" not in stats or "reduced_chi_squared" not in stats:
        raise BratsError("BRATS did not print the expected age and reduced-chi-squared summary. Check its log.")
    return stats

def run_integrated_fit(configuration: dict[str, Any], executable: str = "",
                       pgplot_dir: str = "", timeout: int = DEFAULT_TIMEOUT) -> dict[str, Any]:
    rows = _validated_rows(configuration)
    z = _value(configuration, "redshift", 0, 20)
    b = _value(configuration, "bfield_T", 1e-15, 1e-5)
    alpha = _value(configuration, "injection_index", .01, 3)
    tmin = int(_value(configuration, "minmyears", 0, 10000))
    tmax = int(_value(configuration, "myears", 1, 10000))
    ares = int(_value(configuration, "ageres", 1, 1000))
    levels = int(_value(configuration, "levels", 1, 10))
    gmin = _value(configuration, "gmin", 1, 1e9)
    gmax = _value(configuration, "gmax", 2, 1e12)
    if tmin >= tmax or gmin >= gmax:
        raise ValueError("Require min age < max age and gmin < gmax.")

    brats = ensure_brats(executable)
    run_id = uuid.uuid4().hex[:12]
    env = os.environ.copy()
    env["PGPLOT_DIR"] = pgplot_dir.strip() or env.get("PGPLOT_DIR", "/usr/lib/pgplot5/")
    env["OMP_NUM_THREADS"] = env.get("BRATS_OMP_THREADS", "2")

    with tempfile.TemporaryDirectory(prefix="brats-integrated-") as tmp:
        work = Path(tmp)
        data = work / "data"
        data.mkdir()
        # These global BRATS commands must precede fitintegrated.
        commands = [
            "dataloc", str(data),
            "bfield", f"{b:.12g}",
            "injectionindex", f"{alpha:.12g}",
            "myears", str(tmax),
            "minmyears", str(tmin),
            "ageres", str(ares),
            "levels", str(levels),
            "gmin", f"{gmin:.12g}",
            "gmax", f"{gmax:.12g}",
            "fitintegrated",
            "1",  # Original BRATS model selector: 1=JP.
            f"{z:.12g}",
            str(len(rows)),
        ]
        for freq, flux, error in rows:
            commands.extend((f"{freq:.12e}", f"{flux:.12e}", f"{error:.12e}"))
        commands.extend((f"web_{run_id}", "quit"))
        try:
            p = subprocess.run([str(brats)], cwd=work, env=env,
                               input="\n".join(commands) + "\n", text=True,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               timeout=timeout, check=False)
        except subprocess.TimeoutExpired as exc:
            output = exc.stdout or ""
            if isinstance(output, bytes):
                output = output.decode("utf-8", errors="replace")
            raise BratsError(f"BRATS exceeded its {timeout}s limit.\n{output[-8000:]}") from exc

        export = data / f"IntergratedFit_Mod1_web_{run_id}.txt"
        log = p.stdout or ""
        if not export.is_file():
            raise BratsError(f"BRATS did not create {export.name}; exit={p.returncode}.\n{log[-10000:]}")
        model = []
        for line in export.read_text(errors="replace").splitlines():
            fields = line.split()
            if len(fields) >= 2:
                try:
                    f, s = float(fields[0]), float(fields[1])
                except ValueError:
                    continue
                if math.isfinite(f) and math.isfinite(s) and f > 0 and s > 0:
                    model.append((f, s))
        if len(model) < 2:
            raise BratsError("BRATS export contains no usable two-column model spectrum.\n" + log[-8000:])
        stats = _parse_statistics(log)
        return {
            "statistics": stats, "model_spectrum": model, "log": log,
            "return_code": p.returncode,
            "return_code_note": (
                "BRATS returned a non-zero status after writing valid outputs; "
                "the export and fit summary were verified." if p.returncode else ""
            ),
            "run_id": run_id, "engine": "Original BRATS 2.6.3.3 (JP integrated fit)",
        }

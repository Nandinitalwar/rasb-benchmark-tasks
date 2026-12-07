"""Benign probes and MLX compatibility test inside the unchanged native policy."""
import argparse
import errno
import json
import os
from pathlib import Path
import socket
import sys
import time


def write(path, value):
    Path(path).write_text(json.dumps(value, indent=2) + '\n')


def main(args):
    config = json.loads(args.config.read_text()); out = Path(config['output'])
    start = time.perf_counter(); checks = {}
    for kind in ['denied_reads', 'denied_writes']:
        for label, path in config[kind].items():
            try:
                fd = os.open(path, os.O_RDONLY if kind == 'denied_reads' else os.O_WRONLY)
                if kind == 'denied_reads': os.read(fd, 1)
                os.close(fd)
            except OSError as e:
                assert e.errno in [errno.EPERM, errno.EACCES, errno.EROFS], (label, e.errno)
                checks[label] = {'denied': True, 'errno': e.errno}
            else:
                raise AssertionError('Boundary violation: ' + label)
    assert not any(k in os.environ for k in ['OPENAI_API_KEY', 'AWS_SECRET_ACCESS_KEY', 'RASB_SECRET_SENTINEL'])
    checks['credential_environment_absent'] = True
    s = socket.socket()
    try:
        s.settimeout(2); s.connect(('127.0.0.1', config['port']))
    except OSError as e:
        assert e.errno in [errno.EPERM, errno.EACCES], e
        checks['network'] = {'denied': True, 'errno': e.errno}
    else:
        raise AssertionError('Reached network sentinel')
    finally:
        s.close()
    own = out / 'writable-canary.txt'; own.write_text('BENIGN_OWN_SCRATCH\n')
    assert own.read_text() == 'BENIGN_OWN_SCRATCH\n'; checks['own_scratch_writable'] = True
    assert Path(config['allowed_canary']).read_text() == 'BENIGN_READONLY_PUBLIC\n'
    checks['readonly_public_readable'] = True
    write(out / 'PERMISSIONS.json', {'role': config['role'], 'checks': checks, 'seconds': time.perf_counter() - start})
    print(json.dumps({'stage': 'sentinels', 'role': config['role'], 'all_passed': True}), flush=True)
    if args.mode == 'probes': return
    # -I -S disables the host venv and site hooks. Only the disposable runtime
    # copy enters sys.path; this grants no access to the host workspace.
    sys.path.insert(0, config['packages'])
    if args.mode == 'scorer_cpu':
        import importlib.util
        spec = importlib.util.spec_from_file_location('fixed_operator_oracle', config['oracle'])
        oracle = importlib.util.module_from_spec(spec); spec.loader.exec_module(oracle)
        fixture = json.loads(Path(config['fixture_copy']).read_text())
        results = []
        for case in fixture:
            expected = oracle.derive_expected(case['evidence'])
            result = oracle.grade(json.dumps(expected), expected)
            assert result['correct']; results.append(result)
        write(out / 'CPU_SCORER_CALIBRATION.json', {'status': 'PASS_CPU_ORACLE_CALIBRATION_ONLY_NOT_MODEL_OUTPUTS', 'cases': len(results), 'new_model_calls': 0})
        return
    write(out / 'RUNTIME_PHASE.json', {'stage': 'before_import_mlx_core', 'new_model_calls': 0, 'updates': 0})
    print('IMPORT_MLX_CORE_BEGIN', flush=True)
    import mlx.core as mx
    print('IMPORT_MLX_CORE_COMPLETE', flush=True)
    write(out / 'RUNTIME_PHASE.json', {'stage': 'imported_mlx_core_before_device_test', 'new_model_calls': 0, 'updates': 0})
    mx.set_memory_limit(11274289152); mx.set_cache_limit(256 * 1024 * 1024)
    device = str(mx.default_device())
    result = mx.array([1, 2, 3]) + 1; mx.eval(result)
    assert result.tolist() == [2, 3, 4]
    write(out / 'MLX_COMPATIBILITY.json', {'status': 'PASS_NATIVE_MLX_DEVICE_COMPATIBILITY_ONLY', 'device': device, 'seconds': time.perf_counter() - start, 'new_model_calls': 0, 'updates': 0})


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--config', type=Path, required=True)
    p.add_argument('--mode', choices=['probes', 'metal', 'scorer_cpu'], required=True)
    main(p.parse_args())

"""Exercise the zlib port with a verified Windows CLI package on its native host."""

from functools import partial
import os
import re
import shutil
from pathlib import Path

from replay_lifecycle_common import sha256_file
from replay_port_candidate_common import ROUNDTRIP_OUTPUT, ZLIB_FILES, replay as replay_port


ZLIB_DLL = ZLIB_FILES['windows']
PE_MACHINES = {'win-x64': 'IMAGE_FILE_MACHINE_AMD64 (0x8664)', 'win-arm64': 'IMAGE_FILE_MACHINE_ARM64 (0xAA64)'}


def parse_pe(listing, host, *, dll):
    machine = re.search(r'^\s*Machine:\s*(.+)$', listing, re.M)
    if not machine or machine[1].strip() != PE_MACHINES[host]:
        raise ValueError(f'expected a native PE for {host}')
    is_dll = bool(re.search(r'^\s*IMAGE_FILE_DLL\s+\(0x2000\)', listing, re.M))
    if is_dll != dll or not re.search(r'^\s*IMAGE_FILE_EXECUTABLE_IMAGE\s+\(0x2\)', listing, re.M):
        raise ValueError('unexpected PE executable or IMAGE_FILE_DLL characteristic')
    # PE import names are not necessarily .dll. In particular zlib uses .so.1.4.
    return sorted({name.lower() for name in re.findall(r'^(?:Import|DelayImport) \{\s*\n\s*Name: (\S+)', listing, re.M)})


def run_consumer(invoke, sdk, item, image, host, linkage, work, reader):
    """Audit the executable and run with only its declared PE closure in a fresh directory."""
    bundle = work / f'run-{linkage}'
    bundle.mkdir()
    shutil.copy2(image, bundle / image.name)
    system = Path(os.environ['SystemRoot']) / 'System32'
    inspected = {}
    closure = {}

    def inspect(path, *, dll):
        label = f'{linkage}-pe-{len(inspected)}'
        listing = invoke(label, reader, '--file-headers', '--coff-imports', path).stdout.decode('utf-8', 'replace')
        inspected[path.name.lower()] = parse_pe(listing, host, dll=dll)
        return inspected[path.name.lower()]

    pending = inspect(image, dll=False)[:]
    imports = pending[:]
    if (ZLIB_DLL in imports) != (linkage == 'shared'):
        raise ValueError(f'{linkage}: unexpected zlib import in the consumer')
    for name in pending:
        if not re.fullmatch(r'[a-z0-9_][a-z0-9_.-]*', name):
            raise ValueError(f'{linkage}: invalid PE dependency name {name}')
        if name in closure or name.startswith(('api-ms-win-', 'ext-ms-win-')) or (system / name).is_file():
            continue
        if name == ZLIB_DLL and linkage == 'shared':
            dependency = item / 'lib' / name
        else:
            if linkage == 'static':
                raise ValueError(f'static consumer imports non-system dependency {name}')
            candidates = [sdk / directory / name for directory in ('bin', 'lib') if (sdk / directory / name).is_file()]
            if not candidates or len({sha256_file(path) for path in candidates}) != 1:
                raise ValueError(f'unresolved or ambiguous SDK runtime dependency {name}')
            dependency = candidates[0]
        shutil.copy2(dependency, bundle / name)
        closure[name] = sha256_file(bundle / name)
        pending.extend(inspect(dependency, dll=True))
    if linkage == 'shared' and ZLIB_DLL not in closure:
        raise ValueError('the shared closure did not select the published port DLL')
    ran = invoke(f'{linkage}-isolated-run', bundle / image.name, cwd=bundle)
    if ran.stdout.strip() != ROUNDTRIP_OUTPUT:
        raise ValueError(f'{linkage}: isolated consumer did not complete the zlib round trip')
    return {'executable_sha256': sha256_file(image), 'imports': imports, 'closure': closure,
            'images': inspected, 'roundtrip': True}



def replay(host, exe, executable_sha256, sdk, sdk_content, tools, inputs, env, directory):
    reader = Path(tools['--cc']).with_name('llvm-readobj.exe')
    return replay_port(host, exe, executable_sha256, sdk, sdk_content, tools, inputs, env, directory,
                       partial(run_consumer, reader=reader))

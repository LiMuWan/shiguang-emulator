"""Offline EKA2L1 bridge checks. Run python -B tests/engine_test.py from emulator/."""
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from symbian import engine

RUNTIME = (engine.EXE, 'Qt6Core.dll', 'qt/plugins/platforms/qwindows.dll')
APPS = '0 : Games (0x20003B78)\r\r\n1 : 测试 (入口) (0xeF123456)\r\n'
DEVICE = '1 : 设备乙 (TEST-B, 设备乙, epocver: 9.1)\r\n'
CARD = ('System/Apps/Demo/Demo.app', 'SYSTEM/APPS/Demo/DEMO.AIF')


def output(text, code=0xffffffff):
    # The Qt CLI returns -1 for its list commands, even on success.
    return subprocess.CompletedProcess([], code, stdout=text.encode('utf-8'))


class EngineTests(unittest.TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory(prefix='引擎测试-')))
        self.root = self.base / 'engine'
        self.data = self.root / '设备数据'
        self.enterContext(patch.object(engine, 'ROOT', self.root))
        self.enterContext(patch.object(engine, '_CHILD', None))
        self.network = self.enterContext(patch.object(engine, 'urlopen', side_effect=AssertionError('network')))
        self.cli = self.enterContext(patch.object(subprocess, 'run', side_effect=AssertionError('unexpected CLI')))
        self.gui = self.enterContext(patch.object(subprocess, 'Popen'))
        self.child = self.gui.return_value
        self.child.pid = 1234
        self.child.poll.return_value = None

    def runtime(self):
        for file in RUNTIME:
            path = self.root / file
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b'test marker')

    def select(self, index):
        (self.root / 'config.yml').write_text(
            f'data-storage: "设备数据"\ndevice: {index}\n', encoding='utf-8-sig')

    def devices(self):
        self.runtime()
        self.select(1)
        self.data.mkdir()
        (self.data / 'devices.yml').write_text(
            'TEST-A:\n  model: 设备甲\n  isolated-drives: false\n'
            'OLD:\n  model: 已移除\n  pending-deletion: true\n'
            'TEST-B:\n  model: "设备乙"\n  isolated-drives: true\n', encoding='utf-8')
        for code in ('test-a', 'test-b'):
            (self.data / 'drives/z' / code).mkdir(parents=True)
            rom = self.data / 'roms' / code / 'SYM.ROM'
            rom.parent.mkdir(parents=True)
            rom.write_bytes(b'test marker only')

    def test_device_status_and_missing_firmware(self):
        self.assertFalse(engine.status()['installed'])
        self.devices()
        state = engine.status()
        self.assertTrue(state['ready'])
        self.assertEqual(state['devices'], ['设备甲', '设备乙'])
        self.assertEqual(state['device'], '设备乙')
        self.assertEqual(Path(state['storage']), self.data)
        (self.data / 'roms/test-b/SYM.ROM').write_bytes(b'')
        self.assertFalse(engine.status()['ready'])
        with self.assertRaises(RuntimeError):
            engine.list_apps()
        with self.assertRaises(RuntimeError):
            engine.launch('0x10000001')
        self.gui.assert_not_called()
        self.select(0)
        self.assertTrue(engine.status()['ready'])
        self.select(99)
        self.assertFalse(engine.status()['ready'])

    @unittest.skipUnless(os.name == 'nt', 'Windows-only setup')
    def test_offline_prepare_verifies_archive_and_preserves_profile(self):
        blob = io.BytesIO()
        with ZipFile(blob, 'w') as archive:
            for file in RUNTIME:
                archive.writestr(file, b'not executable')
        data = blob.getvalue()
        digest = 'sha256:' + hashlib.sha256(data).hexdigest()
        metadata = json.dumps({'assets': [dict(name=engine.ASSET, size=len(data),
                              browser_download_url=engine.DOWNLOAD, digest=digest)]}).encode()
        self.network.side_effect = [io.BytesIO(metadata), io.BytesIO(b'x' * len(data)),
                                    io.BytesIO(metadata), io.BytesIO(data)]
        with self.assertRaisesRegex(RuntimeError, '校验'):
            engine.prepare()
        self.assertFalse(self.root.exists())
        self.cli.side_effect = [output('--listapp --run --install --listdevices', 0)]
        self.assertTrue(engine.prepare()['installed'])
        self.assertEqual(self.cli.call_args.args[0][1:], ['--help'])
        self.select(0)
        config = self.root / 'config.yml'
        original = config.read_bytes()
        engine.prepare()
        (self.root / engine.EXE).unlink()
        with self.assertRaises(RuntimeError):
            engine.prepare()
        self.assertEqual(config.read_bytes(), original)
        self.assertEqual(self.network.call_count, 4)

    def test_registration_output_and_cli_failures(self):
        self.devices()
        self.cli.side_effect = [output('Other text (0xAABBCCDD)\n' + APPS),
                                output("Can't get app list server!"), output('', 1),
                                subprocess.TimeoutExpired([], 1)]
        self.assertEqual(engine.list_apps(), [{'name': 'Games', 'uid': '0x20003B78'},
                                              {'name': '测试 (入口)', 'uid': '0xEF123456'}])
        for reason in ('读取', '异常', '超时'):
            with self.assertRaisesRegex(RuntimeError, reason):
                engine.list_apps()

    def test_install_sis_and_sisx_using_relative_ascii_paths(self):
        self.devices()
        for kind in ('sis', 'sisx'):
            with self.subTest(kind=kind):
                source = self.base / ('中文 文件.' + kind)
                source.write_bytes(b'non-executable package stub')
                replies = iter([output(APPS), output(DEVICE), output(APPS + '2 : 新入口 (0x22334455)\n')])
                commands = []

                def fake_cli(argv, **options):
                    self.assertEqual(options['cwd'], self.root)
                    commands.append(argv[1:])
                    if argv[1] == '--install':
                        staged = Path(argv[2])
                        self.assertTrue(argv[2].isascii())
                        self.assertFalse(staged.is_absolute())
                        self.assertEqual(staged.suffix, source.suffix)
                        self.assertEqual((self.root / staged).read_bytes(), source.read_bytes())
                        self.assertEqual(argv[3:], ['--listdevices'])
                    return next(replies)

                self.cli.side_effect = fake_cli
                result = engine.install(source, kind)
                self.assertEqual(result['state'], 'installed')
                self.assertEqual(result['added'], [{'name': '新入口', 'uid': '0x22334455'}])
                self.assertEqual([cmd[0] for cmd in commands], ['--listapp', '--install', '--listapp'])
                self.assertFalse((self.root / commands[1][1]).exists())

    def test_install_failure_and_updates(self):
        self.devices()
        pkg = self.base / 'test.sis'
        pkg.write_bytes(b'test')
        self.cli.side_effect = [output(APPS), output('Installation of SIS failed'),
                                output(APPS), output(DEVICE), output(APPS)]
        with self.assertRaises(RuntimeError):
            engine.install(pkg)
        self.assertEqual(engine.install(pkg)['added'], [])
        with self.assertRaises(ValueError):
            engine.install(pkg, 'n-gage')
        self.gui.assert_not_called()

    def test_setup_launch_uid_and_busy_guard(self):
        self.runtime()
        self.assertEqual(engine.launch()['pid'], self.child.pid)
        self.assertEqual(self.gui.call_args.args[0], [str(self.root / engine.EXE)])
        self.assertTrue(engine.status()['running'])
        with self.assertRaises(RuntimeError):
            engine.launch()
        self.child.poll.return_value = 0
        self.assertFalse(engine.status()['running'])
        self.devices()
        for uid in ('--help', '0x0', '0x123456789', '00000001 --run', 'xyz'):
            with self.assertRaises(ValueError):
                engine.launch(uid)
        self.gui.assert_called_once()
        self.child.poll.side_effect = [0, None]
        engine.launch('ef123456')
        self.assertEqual(self.gui.call_args.args[0][1:], ['--run', '0xEF123456'])
        self.assertEqual(self.gui.call_args.kwargs['cwd'], self.root)

    def test_freedink_uses_a_separate_profile(self):
        self.devices()
        folder = self.root / 'bindings'
        folder.mkdir()
        source = folder / 'default.yml'
        content = '    keycode: 16777220\n  target: 167\n    keycode: 1234\n  target: 167\n'
        source.write_text(content, encoding='utf-8')
        engine.launch('0xf01f9b4d')
        self.assertEqual(self.gui.call_args.args[0][1:],
                         ['--keybindprofile', 'shiguang-freedink', '--run', '0xF01F9B4D'])
        self.assertEqual(source.read_text(encoding='utf-8'), content)
        self.assertEqual((folder / 'shiguang-freedink.yml').read_text(encoding='utf-8'),
                         content.replace('target: 167', 'target: 22', 1))

    def test_ngage2_requires_platform_and_only_stages_on_selected_drive(self):
        self.devices()
        game = self.base / '测试.n-gage'
        game.write_bytes(b'opaque test data')
        self.cli.side_effect = [output('0 : Games (0xFFFFFFFF)\n')] + [output(APPS)] * 4
        with self.assertRaisesRegex(RuntimeError, '客户端'):
            engine.install(game, 'n-gage')
        self.assertFalse(list(self.data.rglob('*.n-gage')))
        for _ in range(2):
            result = engine.install(game, 'n-gage')
            self.assertEqual(result['state'], 'staged')
            self.assertEqual(result['uid'], '0x20003B78')
            self.assertEqual(result['added'], [])
        isolated = self.data / 'drives/test-b/e/n-gage'
        staged, = isolated.glob('*.n-gage')
        self.assertEqual(staged.read_bytes(), game.read_bytes())
        self.assertFalse((self.data / 'drives/e').exists())
        staged.write_bytes(b'existing data')
        with self.assertRaises(RuntimeError):
            engine.install(game, 'n-gage')
        self.assertEqual(staged.read_bytes(), b'existing data')
        self.select(0)
        engine.install(game, 'n-gage')
        shared, = (self.data / 'drives/e/n-gage').glob('*.n-gage')
        self.assertEqual(shared.read_bytes(), game.read_bytes())
        self.assertTrue(all(call.args[0][1:] == ['--listapp'] for call in self.cli.call_args_list))
        self.gui.assert_not_called()

    def card(self, entries=CARD, name='card.zip'):
        path = self.base / name
        with ZipFile(path, 'w', ZIP_DEFLATED) as z:
            for entry in entries:
                z.writestr(entry, b'synthetic card marker')
        return path

    def test_reject_invalid_or_unsafe_cards(self):
        self.devices()
        link = ZipInfo('link')
        link.external_attr = 0o120777 << 16
        for entries in [(), CARD[:1], ('game.n-gage',), ('game.sis',),
                        CARD + ('../outside',), CARD + ('C:/root',), CARD + (link,),
                        CARD + ('system/apps/demo/DEMO.APP',), CARD + ('System/Apps/Other/Other.app',)]:
            with self.subTest(entries=entries), self.assertRaises(ValueError):
                engine.launch_card(self.card(entries))
        self.gui.assert_not_called()
        self.assertFalse((self.base / 'outside').exists())

    def test_ngage1_read_only_zip_and_directory(self):
        self.devices()
        folder = self.base / 'folder/System/Apps/Demo'
        folder.mkdir(parents=True)
        for name in ('Demo.APP', 'Demo.aif'):
            (folder / name).write_bytes(b'marker')
        self.assertTrue(engine.validate_card(self.base / 'folder'))
        game = self.card(CARD + ('System/Apps/Browser/Browser.app', 'System/Apps/Demo_1/Demo_1.app'))
        engine.launch_card(game)
        args = self.gui.call_args.args[0]
        self.assertEqual(args[1:], ['--mount', args[2], '--runng'])
        self.assertEqual((self.root / args[2]).resolve(), game.resolve())

    def test_unicode_card_staging_is_scoped_to_child(self):
        self.devices()
        game = self.card(name='中文卡带.zip')
        # Run the cleanup callback synchronously so the test never races a thread.
        with patch.object(engine.threading, 'Thread') as thread:
            engine.launch_card(game)
            argument = self.gui.call_args.args[0][2]
            self.assertTrue(argument.isascii())
            staged = self.root / argument
            self.assertEqual(staged.read_bytes(), game.read_bytes())
            thread.return_value.start.assert_called_once()
            callback = thread.call_args.kwargs
            callback['target'](*callback['args'])
            self.child.wait.assert_called_once()
            self.assertFalse(staged.exists())
            self.assertTrue(game.exists())


if __name__ == '__main__':
    unittest.main(verbosity=2)

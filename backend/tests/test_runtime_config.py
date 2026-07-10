from __future__ import annotations

from app.services.urania_planner import UraniaRuntimeConfig


def _clear(monkeypatch):
    for key in (
        'MATGEN_AGENT_RUNTIME', 'MATGEN_AGENT_COMMAND', 'MATGEN_URANIA_COMMAND',
        'TCLAW_PI_COMMAND', 'LEGACY_MATGEN_URANIA_RPC_COMMAND', 'MATCLAW_PI_RPC_COMMAND',
    ):
        monkeypatch.delenv(key, raising=False)


def test_canonical_runtime_config_detects_pi_command(monkeypatch):
    _clear(monkeypatch)
    monkeypatch.setenv('MATGEN_AGENT_COMMAND', '/opt/matgen/vendor/pi/pi')
    config = UraniaRuntimeConfig.from_env()
    assert config.kind == 'pi'
    assert config.source == 'explicit'
    assert config.command.endswith('/pi/pi')


def test_legacy_urania_and_tclaw_environment_aliases_are_supported(monkeypatch):
    _clear(monkeypatch)
    monkeypatch.setenv('MATGEN_URANIA_COMMAND', '/opt/matgen/vendor/urania/urania')
    assert UraniaRuntimeConfig.from_env().kind == 'urania'

    _clear(monkeypatch)
    monkeypatch.setenv('TCLAW_PI_COMMAND', '/opt/tclaw/vendor/pi/pi')
    assert UraniaRuntimeConfig.from_env().kind == 'pi'


def test_llm_mode_ignores_rpc_command(monkeypatch):
    _clear(monkeypatch)
    monkeypatch.setenv('MATGEN_AGENT_RUNTIME', 'llm')
    monkeypatch.setenv('MATGEN_AGENT_COMMAND', '/opt/matgen/vendor/pi/pi')
    config = UraniaRuntimeConfig.from_env()
    assert config.kind == 'llm'
    assert config.command == ''

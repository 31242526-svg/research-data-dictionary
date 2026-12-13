import json

import pytest

from ddict.cli import main


def test_cli_profiles_a_cp1252_csv(tmp_path, capsys):
    source = tmp_path / "survey.csv"
    source.write_bytes("name,price\nZo\u00eb,\u20ac12\n".encode("cp1252"))
    output = tmp_path / "profile.json"

    assert main([str(source), "--encoding", "cp1252", "--json", str(output)]) == 0
    profile = json.loads(output.read_text(encoding="utf-8"))
    assert profile["rows"] == 1
    assert [col["stats"]["examples"] for col in profile["column_profiles"]] == [
        ["Zo\u00eb"],
        ["\u20ac12"],
    ]
    assert capsys.readouterr().err == ""


@pytest.mark.parametrize(
    ("arguments", "codec"),
    [
        ([], "utf-8"),
        (["--encoding", "ascii"], "ascii"),
        (["--encoding", "utf-16"], "utf-16"),
    ],
)
def test_decode_error_is_one_line_and_leaves_outputs_unwritten(tmp_path, capsys, arguments, codec):
    source = tmp_path / "legacy.csv"
    source.write_bytes("name\nZo\u00eb\n".encode("cp1252"))
    markdown = tmp_path / "dictionary.md"
    markdown.write_text("existing report", encoding="utf-8")
    output = tmp_path / "profile.json"

    assert main([str(source), *arguments, "-o", str(markdown), "--json", str(output)]) == 2
    stdout, stderr = capsys.readouterr()
    assert stdout == ""
    assert len(stderr.splitlines()) == 1
    assert "legacy.csv" in stderr and codec in stderr
    assert "--encoding cp1252" in stderr and "--encoding latin-1" in stderr
    assert markdown.read_text(encoding="utf-8") == "existing report"
    assert not output.exists()


@pytest.mark.parametrize("codec", ["no-such-codec", "base64"])
def test_invalid_text_codec_has_a_friendly_error(tmp_path, capsys, codec):
    source = tmp_path / "survey.csv"
    source.write_text("name\nA\n", encoding="utf-8")

    assert main([str(source), "--encoding", codec]) == 2
    stdout, stderr = capsys.readouterr()
    assert stdout == ""
    assert len(stderr.splitlines()) == 1
    assert "survey.csv" in stderr and codec in stderr
    assert "encoding" in stderr

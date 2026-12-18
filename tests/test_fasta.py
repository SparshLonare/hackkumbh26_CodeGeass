from src.med02.data.fasta import mutations_from_fasta

REF = "MKTAYIAKQRQISFVKSHFSRQ"


def test_substitution_called():
    q = REF[:5] + "W" + REF[6:]
    out = mutations_from_fasta(f">m1\n{q}\n", REF)
    assert [str(m) for m in out["m1"]["mutations"]] == [f"{REF[5]}6W"]


def test_wildtype_has_no_mutations():
    out = mutations_from_fasta(f">wt\n{REF}\n", REF)
    assert out["wt"]["mutations"] == []


def test_multi_record_and_fragment():
    frag = REF[4:15]
    out = mutations_from_fasta(f">a\n{REF}\n>b\n{frag}\n", REF)
    assert set(out) == {"a", "b"}
    assert out["b"]["mutations"] == []

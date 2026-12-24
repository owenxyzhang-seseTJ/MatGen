from rdkit import Chem
from pxmof.chemistry import catalog, compile_one


def test_builtin_smiles():
    for name, entry in catalog().items():
        smiles = entry if isinstance(entry, str) else entry["smiles"]
        assert Chem.MolFromSmiles(smiles) is not None, name


def test_custom_donors(tmp_path):
    v = compile_one(
        "P",
        {"smiles": "n1ccc(-c2ccncc2)cc1", "mode": "pyridyl", "donor_indices": [0, 7]},
        tmp_path,
    )
    assert v[0]["types"] == ["axial", "axial"]

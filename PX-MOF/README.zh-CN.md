# PX-MOF 使用说明

输入一种金属和一种或多种配体，生成多组周期结构候选。程序内置 Zn、Cu、Co 的部分二价节点模型，也可从中性配体的 SMILES 生成构象。无需指定拓扑名、晶胞或实验 CIF。

## 快速运行

在包含 pyproject.toml 的目录中执行。推荐 Python 3.12 和独立虚拟环境。

```bash
python -m pip install .
px-mof --list
px-mof --metal Zn --ligand BDC --ligand BIPY -o runs/mixed
px-mof examples/zinc.json -o runs/zinc
```

每次指定一个新目录。用命令行直接指定配体时，默认最多选两个金属节点。示例文件有各自的搜索范围。BDC 为对苯二甲酸，BIPY 为 4,4′-联吡啶。使用两个配体时，每个候选都必须包含二者。

## 输入自己的配体

将下列内容保存为 my.json，执行 `px-mof my.json -o runs/my`。

```json
{
  "metal": "Zn",
  "ligands": {
    "acid": "O=C(O)c1ccc(C(=O)O)cc1",
    "pillar": {"smiles":"n1ccc(-c2ccncc2)cc1","mode":"pyridyl"}
  },
  "counts": {"node":[1,2],"acid":[1,4],"pillar":[1,2]},
  "dims": [2,3],
  "packing": ["slip","double","flip","bulk","pair"],
  "seed": 42,
  "samples": 60,
  "budget": 12,
  "conformers": 1
}
```

- 配体值为 null 时从内置表按名称查找。直接填写 SMILES 时默认识别羧酸。含氮配体用 pyridyl 或 amine 模式。可用 donor_indices 指定 RDKit 从 0 起算的供体编号。羧酸模式对应与羧基碳直接相连的骨架碳。
- counts 为单张网的计量区间。node 指节点个数，一个双核桨轮算一个节点。默认每种配体 1–6 个。每次选择一种节点模式。具体节点名见 [英文说明](README.md)。
- slip 是剪切堆积，double 是平移双层，flip 是半转双层，bulk 是三维单网，pair 是平移双网。双网仅检查初始直边模型中的短环套连，原子级互穿还需复核。
- samples 控制每种配比和维度的抽样次数，budget 控制进入几何优化的备选图上限。增大 conformers 可以尝试更多构象，也会增加成本。

## 结果复核

先看 summary.csv 的节点、维度和堆积方式，再用晶体学软件打开 CIF。每个候选的 JSON 给出周期键、供体、配体构象和接触检查。键的索引从 0 开始，晶胞偏移以配套的未折回 extxyz 为准。input.json、versions.json 与 audit.json 用于复算和检查失败原因。

若 audit.json 为空，检查节点和端口是否兼容，以及电荷与配比是否允许。rank_impossible 表示独立回路数量不足。contacts 表示有短接触或周期键异常。增加计量上限与搜索预算可能找到新候选。

排序优先考虑最大端口闭合误差，再考虑初始角度失配。计数包含不同堆积、超胞和可能等价的构型。模型没有计算溶剂、实际成核、相稳定性、能带或合成成功率。候选用于后续弛豫与实验对照。Co 和 Zn 共用部分初始几何参数。N16、N409 片段来源和许可见 [PORMAKE_LICENSE.md](PORMAKE_LICENSE.md)。

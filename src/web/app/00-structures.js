AV.module('structures', function (Structures) {
  // ---------- 结构表 ----------
  'use strict';
  var $ = AV.$;
  Structures.coarseOf = coarseOf; Structures.teachColor = teachColor; Structures.kindOf = kindOf;
  var GROUPS = [
    { id: 'surface', name: '体表分区和标志线', color: '#e3b9a0' },
    { id: 'chest', name: '胸廓和上肢带骨', color: '#d8ccb0' },
    { id: 'attach', name: '肌附着点（红起点，蓝止点）', color: '#d2453a' },
    { id: 'lig', name: '胸廓的连结', color: '#d9d2bf' },
    { id: 'mus_sup', name: '胸壁浅层肌和上肢带肌', color: '#b0473d' },
    { id: 'mus_wall', name: '胸壁固有肌', color: '#9e4239' },
    { id: 'mus_back', name: '背深肌', color: '#94463b' },
    { id: 'fascia', name: '筋膜', color: '#d8cfb6' },
    { id: 'peri', name: '胸膜和心包', color: '#e6d3b8' },
    { id: 'lung', name: '肺', color: '#d8a196' },
    { id: 'air', name: '气管和支气管', color: '#d9c8be' },
    { id: 'pvs', name: '肺内血管', color: '#4a6fb3' },
    { id: 'medi', name: '纵隔其他结构', color: '#a9bfca' },
    { id: 'great', name: '大血管', color: '#b9473f' },
    { id: 'art2', name: '胸壁和颈根部的动脉', color: '#c8473d' },
    { id: 'vein2', name: '胸壁和颈根部的静脉', color: '#3f69b0' },
    { id: 'nerve', name: '神经和脊髓', color: '#e2c04a' },
    { id: 'lymph', name: '淋巴结和淋巴管（全身）', color: '#86b35e' },
    { id: 'abd', name: '膈下的器官', color: '#8f4c3e' },
    { id: 'cor', name: '冠状动脉', color: '#d8402f' },
    { id: 'cvein', name: '心的静脉', color: '#4f78c9' },
    { id: 'wall', name: '心房心室壁', color: '#a8544a' },
    { id: 'valve', name: '瓣膜', color: '#e3d2a4' },
    { id: 'chord', name: '腱索', color: '#eee4c9' },
    { id: 'pap', name: '乳头肌和肉柱', color: '#c88463' },
    { id: 'cond', name: '心传导系（示意）', color: '#e8b828' }
  ]; Structures.GROUPS = GROUPS;
  var SUB = { aorta: 'great', pa: 'great', pvein: 'great', cava: 'great', pa2: 'pvs', pv2: 'pvs', cart: 'air' };
  // 全身其他部位的结构组（按部位和系统），默认隐藏，由各步骤显示
  var BODYG = __BODYG__;
  BODYG.forEach(function (g) { GROUPS.push(g); });
  function coarseOf(sub) {
    if (SUB[sub]) return SUB[sub];
    var m = /^mus_(ul|ll|hd|bk|ab|pl)_/.exec(sub);
    if (m) return 'mus_' + { ul: 'ul', ll: 'll', hd: 'head', bk: 'back', ab: 'abd', pl: 'pel' }[m[1]];
    if (/^cns_/.test(sub)) return 'cns';
    if (/^sense_/.test(sub)) return 'sense';
    if (/^lymph_/.test(sub)) return 'lymph';
    return sub;
  }
  var CTX = { cns: 1, sense: 1, teeth: 1, chest: 1, peri: 1, lung: 1, air: 1, pvs: 1, medi: 1, cond: 1, lig: 1, mus_sup: 1, mus_wall: 1, mus_back: 1, art2: 1, vein2: 1, nerve: 1, lymph: 1, fascia: 1, surface: 1, abd: 1, attach: 1 }; Structures.CTX = CTX;
  var COLOR = { aorta: 0xb9473f, pa: 0x4a6fb3, pvein: 0xcf7468, cava: 0x3b5c9e, cor: 0xd8402f, cvein: 0x4f78c9, wall: 0xa8544a, valve: 0xe3d2a4, chord: 0xeee4c9, pap: 0xc88463,
    chest: 0xd8ccb0, peri: 0xe6d3b8, cond: 0xe8b828, lig: 0xd9d2bf, mus_sup: 0xb0473d, mus_wall: 0x9e4239, mus_back: 0x94463b,
    art2: 0xc8473d, vein2: 0x3f69b0, nerve: 0xe2c04a, lymph: 0x86b35e, fascia: 0xe2dac4, attach: 0xd2453a, surface: 0xe8c2a8, abd: 0x8f4c3e, lung: 0xcfa49b, medi: 0xa9bfca, pa2: 0x4a6fb3, pv2: 0xcf7468, air: 0xd9c8be, cart: 0xbcd3de };
  var CUT = { wall: 0x6e2b27, valve: 0xb9a674, pap: 0x8c4f3a, chest: 0xa3977b, lung: 0x8f6a64, mus_sup: 0x7a2f28, mus_wall: 0x7a2f28, mus_back: 0x7a2f28, lig: 0xb5ad98 }; Structures.CUT = CUT;
  var PART_COLOR = { ra: 0xb7695c, la: 0xbd7466, rv: 0xa8544a, lv: 0x9c4840, ivs: 0x8a3c35, thymus: 0xd6b58a, eso: 0xc2977d,
    azygos: 0x4a6fb3, vagus_r: 0xd8c24a, vagus_l: 0xd8c24a, diaph: 0x9d5f58, lung_rs: 0xd8a196, lung_ls: 0xd8a196, lung_rm: 0xd6be8a, lung_ri: 0xb5a0c6, lung_li: 0xb5a0c6,
    hil_l: 0x9f8a86, hil_r: 0x9f8a86, lb12: 0xde7d44, pleura: 0xbfd2e0, peri: 0xe6d3b8, san: 0xf2a23a, avn: 0xf2a23a, his: 0xe8b828, lbb: 0xe8b828, rbb: 0xe8b828, smt: 0xc07a5c,
    int_a: 0xe0892f, int_m: 0xe0892f, int_p: 0xe0892f, bach: 0xe0892f, purk_l: 0xf3d36b, purk_r: 0xf3d36b,
    phren_r: 0xf0c93a, phren_l: 0xf0c93a, rln_r: 0xe7b43a, rln_l: 0xe7b43a, tduct: 0xa6d27d, thyroid: 0xb5564c, cord: 0xf1e6c8, dura: 0xd9cfae };
  BODYG.forEach(function (g) { CTX[g.id] = 1; });
  var MUSPAL = [0xb0473d, 0xbf5a49, 0x9c3f37, 0xc56c55, 0x8f3a33, 0xa9533f];
  function hashId(id) { var h = 0; for (var i = 0; i < id.length; i++) h = (h * 31 + id.charCodeAt(i)) | 0; return Math.abs(h); }
  // 肺段和段支气管按编号配色，S3 和 B3 同色
  var SEGCOL = [0, 0xd9604c, 0xe39a3b, 0xd8c645, 0x7fbf55, 0x3fa98c, 0x4f9fd6, 0x6a72d1, 0x9b65c9, 0xc95fa0, 0x8a6a4f];
  var AMP = { lv: 1.0, rv: 1.35, ra: 0.9, la: 0.3, ivs: 0.7 }; Structures.AMP = AMP;
  var META = __META__; Structures.META = META;
  var SPECS = __SPECS__; Structures.SPECS = SPECS;
  var STEPS = __STEPS__; Structures.STEPS = STEPS;
  function teachColor(id, sub) {
    if (PART_COLOR[id]) return PART_COLOR[id];
    if (META[id] && META[id].col) return META[id].col;
    if (sub === 'perit') return /bare_area/.test(id) ? 0x9a5a48 : 0xe8d6a6;
    if (sub === 'space') return 0x6fa8de;
    if (LIGS[id]) return id === 's_perineal_body' ? 0xc9a48f : 0xddd5c2;
    var m = /^s[RL](\d+)$/.exec(id) || /^[rl]b(\d+)$/.exec(id);
    if (m && SEGCOL[Number(m[1])]) return SEGCOL[Number(m[1])];
    if (/^cc\d+_[rl]$/.test(id)) return 0xb7c9d3;
    if (/^t\d+$/.test(id)) return 0xd3c5a6;
    if (/^rib\d+_[rl]$/.test(id)) return 0xe0d4b8;
    if (/^disc_/.test(id)) return 0xc9d6dc;
    if (/^np_/.test(id)) return 0xe7e0c2;
    if (sub === 'attach' || /^att_/.test(sub)) return META[id] && META[id].att === 'i' ? 0x3a6fd2 : 0xd2453a;
    if (/^line_/.test(id)) return 0x1f3d6e;
    if (/^reg_/.test(id)) return [0xe9c4a6, 0xdcb39a, 0xf0d2b8, 0xd9b6a2, 0xe6bfa0][hashId(id.replace(/_[rl]$/, '')) % 5];
    if (id === 'liver') return 0x8a3f33;
    if (id === 'stomach') return 0xc98d7a;
    if (id === 'spleen') return 0x7d3a3f;
    if (/plex$|^pplex_|^vtr_/.test(id)) return 0xe8c75a;
    if (/^mus_/.test(sub)) return MUSPAL[hashId(id.replace(/_[rl]$/, '')) % MUSPAL.length];
    if (COLOR[sub]) return COLOR[sub];
    return bodyColor(id, sub);
  }
  var VISC_COL = [[/liver/, 0x8a3f33], [/gallbladder|bile|cystic/, 0x5f8a3c], [/pancrea/, 0xd9a86c], [/duoden|jejun|ile/, 0xd69a86], [/colon|caec|appendix|taenia/, 0xc79a7c],
    [/omentum|meso/, 0xe2c38f], [/kidney|renal_pelvis/, 0x7e3a33], [/supraren/, 0xc9a24a], [/ureter|bladder|urethra/, 0xd4b48c], [/prostate|seminal|ductus|ejacul/, 0xc78f7c],
    [/testis|epididym/, 0xd9c2b0], [/penis|glans/, 0xc77f72], [/tongue/, 0xc36a63], [/gingiva|palate|uvula/, 0xd18b84], [/pharyn|epiglott|mucosa/, 0xd49a8d],
    [/parotid|submandibular|sublingual/, 0xd8b07a], [/cartilage/, 0xbcd3de]];
  var CNS_COL = { cns_cortex: 0xdcb4a3, cns_deep: 0xc99a8a, cns_stem: 0xd6b19c, cns_cbl: 0xcf9f8e, cns_vent: 0x7fa8d6, cns_mening: 0xd9cfae, cns_cord: 0xe9dcc2 };
  function bodyColor(id, sub) {
    if (/^bone_/.test(sub)) return /cartilage|meniscus/.test(id) ? 0xbcd3de : 0xdcd0b4;
    if (sub === 'teeth') return 0xf1ece0;
    if (/^joint_/.test(sub)) return /disc|nucleus|meniscus|labrum|cartilage|symphysis/.test(id) ? 0xc9d6dc : 0xd9d2bf;
    if (/^fasc_/.test(sub)) return /bursa/.test(id) ? 0xa9c7d9 : /sheath/.test(id) ? 0xc6dbe6 : 0xe2dac4;
    if (/^art_/.test(sub)) return 0xc8473d;
    if (/^vein_/.test(sub)) return 0x3f69b0;
    if (/^nerve_/.test(sub)) return 0xe2c04a;
    if (/^lymph_/.test(sub)) return /tonsil/.test(id) ? 0xc77d79 : 0x86b35e;
    if (/^att_/.test(sub)) return META[id] && META[id].att === 'i' ? 0x3a6fd2 : 0xd2453a;
    if (sub === 'surf_hair') return 0x4a3527;
    if (/^surf_/.test(sub)) return /nail/.test(id) ? 0xf0d9cf : [0xe9c4a6, 0xdcb39a, 0xf0d2b8, 0xd9b6a2, 0xe6bfa0][hashId(id.replace(/_[rl]$/, '')) % 5];
    if (CNS_COL[sub]) return /tract|fasciculus/.test(id) ? [0x6fa3d8, 0xd8786f, 0x8bc47a, 0xd6a957, 0xa98bd0][hashId(id.replace(/_[rl]$/, '')) % 5] : /hypophysis|pineal/.test(id) ? 0xd38b78 : CNS_COL[sub];
    if (sub === 'sense_eye') return /cornea|lens|vitreous|chamber/.test(id) ? 0xcfe3ea : /iris/.test(id) ? 0x6b4b34 : /retina/.test(id) ? 0xd37b5e : /lacrimal|nasolacrimal/.test(id) ? 0xd8b07a : 0xf2efe8;
    if (sub === 'sense_ear') return /tympanic/.test(id) ? 0xe7d6c3 : 0xe0c9a8;
    if (/^visc_/.test(sub)) { for (var i = 0; i < VISC_COL.length; i++) if (VISC_COL[i][0].test(id)) return VISC_COL[i][1]; return 0xc9907e; }
    return 0xbbbbbb;
  }
  var LIGS = { s_ligamentum_teres: 1, s_ligamentum_venosum: 1, s_medial_umbilical_lig_r: 1, s_medial_umbilical_lig_l: 1, s_perineal_body: 1 };
  function kindOf(id, sub) {
    if (LIGS[id]) return 8;
    if (sub === 'derm' || sub === 'cutan' || sub === 'space') return 15;
    if (sub === 'perit') return 14;
    if (/^mus_/.test(sub)) return 16;
    if (/^bone_/.test(sub) || sub === 'teeth') return /cartilage/.test(id) ? 8 : 9;
    if (/^joint_/.test(sub)) return 8;
    if (/^fasc_/.test(sub)) return 14;
    if (/^art_/.test(sub)) return 4;
    if (/^vein_/.test(sub)) return 5;
    if (/^nerve_/.test(sub) || sub === 'cns_cord') return 12;
    if (/^lymph_/.test(sub)) return 11;
    if (/^att_/.test(sub)) return 15;
    if (sub === 'surf_hair') return 15;
    if (/^surf_/.test(sub)) return 17;
    if (/^cns_/.test(sub)) return sub === 'cns_mening' ? 14 : sub === 'cns_vent' ? 15 : 18;
    if (/^sense_/.test(sub)) return /cornea|lens|vitreous|chamber/.test(id) ? 15 : 18;
    if (/^visc_/.test(sub)) return /cartilage/.test(id) ? 8 : /colon|jejun|duoden|bladder|ureter|urethra|pharyn/.test(id) ? 10 : 18;
    if (sub === 'attach' || /^line_/.test(id)) return 15;
    if (/^reg_/.test(id)) return 17;
    if (sub === 'fascia') return 14;
    if (sub === 'abd') return 18;
    if (id === 'thycart' || id === 'cricoid' || /^np_/.test(id)) return 8;
    if (sub === 'lig') return 8;
    if (sub === 'art2') return 4;
    if (sub === 'vein2' || id === 'tduct') return 5;
    if (id === 'dura') return 14;
    if (sub === 'nerve') return 12;
    if (sub === 'lymph' || id === 'thyroid') return 11;
    if (/^(clav|scap)_[rl]$/.test(id) || id === 'c7' || id === 'l1') return 9;
    if (id === 'peri' || id === 'pleura') return 14;
    if (sub === 'cond') return 15;
    if (sub === 'wall') return 1;
    if (sub === 'valve' || sub === 'chord') return 2;
    if (sub === 'pap') return 3;
    if (sub === 'aorta' || sub === 'pa' || sub === 'cor') return 4;
    if (sub === 'pvein' || sub === 'cava' || sub === 'cvein' || sub === 'pa2' || sub === 'pv2' || id === 'azygos') return 5;
    if (sub === 'lung') return 6;
    if (sub === 'air') return 7;
    if (sub === 'cart' || /^cc\d+_[rl]$/.test(id)) return 8;
    if (id === 'manub' || id === 'sternum' || id === 'xiph' || /^rib\d+_[rl]$/.test(id) || /^t\d+$/.test(id)) return 9;
    if (id === 'eso') return 10;
    if (id === 'thymus') return 11;
    if (id === 'vagus_r' || id === 'vagus_l') return 12;
    if (id === 'diaph') return 13;
    return 5;
  }

});

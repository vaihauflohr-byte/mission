# -*- coding: utf-8 -*-
"""Agrandit un dessin de BD 4 fois (réseau libre Real-ESRGAN « anime 6B », calculé ici, sans carte graphique)."""
import zipfile, pickle, io, collections, os, sys, numpy as np
ICI = os.path.dirname(os.path.abspath(__file__))


def poids(f):
    """Lit les poids sans exécuter de code : seules trois classes connues sont admises."""
    z = zipfile.ZipFile(f); rac = [n for n in z.namelist() if n.endswith('data.pkl')][0][:-8]
    class Lecteur(pickle.Unpickler):
        def find_class(s, m, n):
            if (m, n) == ('collections', 'OrderedDict'): return collections.OrderedDict
            if (m, n) == ('torch._utils', '_rebuild_tensor_v2'): return lambda st, off, size, stride, *a: np.lib.stride_tricks.as_strided(st[off:], size, [x * 4 for x in stride]).copy() if size else st[off]
            if (m, n) == ('torch', 'FloatStorage'): return 'f4'
            raise pickle.UnpicklingError('classe refusée : %s.%s' % (m, n))
        def persistent_load(s, p): return np.frombuffer(z.read(rac + 'data/' + p[2]), p[1])
    d = Lecteur(io.BytesIO(z.read(rac + 'data.pkl'))).load(); return d.get('params_ema', d.get('params', d))


def modele(W):
    import onnx
    from onnx import helper as h, numpy_helper as nh, TensorProto as T
    N, I = [], []; k = [0]
    def nom(): k[0] += 1; return 't%d' % k[0]
    def conv(x, n):
        for s_ in ('weight', 'bias'): I.append(nh.from_array(np.ascontiguousarray(W[n + '.' + s_], np.float32), n + '.' + s_))
        o = nom(); N.append(h.make_node('Conv', [x, n + '.weight', n + '.bias'], [o], pads=[1, 1, 1, 1])); return o
    def lr(x): o = nom(); N.append(h.make_node('LeakyRelu', [x], [o], alpha=.2)); return o
    def add(a, b): o = nom(); N.append(h.make_node('Add', [a, b], [o])); return o
    def fois(x): o = nom(); N.append(h.make_node('Mul', [x, 'k02'], [o])); return o
    def cat(L): o = nom(); N.append(h.make_node('Concat', L, [o], axis=1)); return o
    def x2(x): o = nom(); N.append(h.make_node('Resize', [x, '', 'ech'], [o], mode='nearest', coordinate_transformation_mode='asymmetric', nearest_mode='floor')); return o
    I.append(nh.from_array(np.array(.2, np.float32), 'k02')); I.append(nh.from_array(np.array([1, 1, 2, 2], np.float32), 'ech')); f0 = conv('x', 'conv_first'); x = f0
    for b in range(1 + max(int(n.split('.')[1]) for n in W if n.startswith('body.'))):
        e = x
        for r in (1, 2, 3):
            L = [x]
            for c in range(1, 5): L.append(lr(conv(cat(L) if len(L) > 1 else L[0], 'body.%d.rdb%d.conv%d' % (b, r, c))))
            x = add(fois(conv(cat(L), 'body.%d.rdb%d.conv5' % (b, r))), x)
        x = add(fois(x), e)
    x = add(f0, conv(x, 'conv_body')); x = lr(conv(x2(x), 'conv_up1')); x = lr(conv(x2(x), 'conv_up2')); y = conv(lr(conv(x, 'conv_hr')), 'conv_last'); N.append(h.make_node('Identity', [y], ['y']))
    g = h.make_graph(N, 'g', [h.make_tensor_value_info('x', T.FLOAT, [1, 3, None, None])], [h.make_tensor_value_info('y', T.FLOAT, [1, 3, None, None])], I); m = h.make_model(g, opset_imports=[h.make_opsetid('', 13)]); m.ir_version = 8; return m.SerializeToString()


_S = None
def agrandir(a, tuile=192, marge=14):
    """a : image RVB uint8. Rend l'image 4 fois plus grande."""
    global _S
    if _S is None:
        import onnxruntime as ort
        o = ort.SessionOptions(); o.intra_op_num_threads = 2; _S = ort.InferenceSession(modele(poids(os.path.join(ICI, 'modele/RealESRGAN_x4plus_anime_6B.pth'))), o, providers=['CPUExecutionProvider'])
    H, W = a.shape[:2]; out = np.zeros((H * 4, W * 4, 3), np.uint8); b = np.pad(a, ((marge, marge), (marge, marge), (0, 0)), mode='reflect').astype(np.float32) / 255
    for y in range(0, H, tuile):
        for x in range(0, W, tuile):
            h_, w_ = min(tuile, H - y), min(tuile, W - x); t = b[y:y + h_ + 2 * marge, x:x + w_ + 2 * marge].transpose(2, 0, 1)[None]
            r = _S.run(None, {'x': np.ascontiguousarray(t)})[0][0].transpose(1, 2, 0)[4 * marge:4 * (marge + h_), 4 * marge:4 * (marge + w_)]; out[4 * y:4 * (y + h_), 4 * x:4 * (x + w_)] = (np.clip(r, 0, 1) * 255 + .5).astype(np.uint8)
    return out

import sys, h5py
for f in sys.argv[1:]:
    print('==', f)
    with h5py.File(f, 'r') as h:
        def v(n, o):
            if isinstance(o, h5py.Dataset): print('  ', n, o.shape, o.dtype, {k: (o.attrs[k] if o.attrs[k].size < 4 else '...') for k in o.attrs if k in ('scale_factor','add_offset','units','_FillValue','radiance_scales','radiance_offsets','band_names')})
        h.visititems(v)

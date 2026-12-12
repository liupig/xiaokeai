"""Soften the contrast of the donor's drawn nose and Cycles skin under the portrait lights."""
def soften_skin(scene):
    face = scene['原脸微调0']
    graph = face.node_tree
    nodes = graph.nodes
    output = nodes.get('Material Output').inputs['Surface']
    previous = output.links[0].from_socket
    plate = nodes['Principled BSDF'].inputs['Base Color'].links[0].from_socket
    fill = nodes.new('ShaderNodeEmission')
    fill.label = '肤色反光'
    fill.inputs['Strength'].default_value = .97
    graph.links.new(plate, fill.inputs['Color'])
    mix = nodes.new('ShaderNodeMixShader')
    mix.label = '面颊柔光'
    mix.inputs[0].default_value = .34
    graph.links.new(previous, mix.inputs[1])
    graph.links.new(fill.outputs[0], mix.inputs[2])
    graph.links.new(mix.outputs[0], output)

    original_nose = scene['发布原脸6']
    nose = original_nose.copy()
    nose.name = '原鼻线 · 淡描'
    scene['原脸微调6'] = nose
    graph = nose.node_tree
    group = graph.nodes['mmd_shader']
    opacity = group.inputs['Base Alpha']
    source = opacity.links[0].from_socket
    line = graph.nodes.new('ShaderNodeMath')
    line.operation = 'MULTIPLY'
    line.inputs[1].default_value = .27
    graph.links.new(source, line.inputs[0])
    graph.links.new(line.outputs[0], opacity)
    # The undersides of the upper lids double-shadow the eye whites in Cycles.
    # Lift the native colour through its own alpha, preserving the eyelid cutout.
    for i, label, lift in [(5, '原巩膜 · 柔光', .45), (11, '原眼底 · 柔光', .45), (10, '原虹膜 · 透光', .32)]:
        eye = scene['原脸微调'+str(i)].copy()
        eye.name = label
        scene['原脸微调'+str(i)] = eye
        graph = eye.node_tree
        nodes = graph.nodes
        tex = nodes['mmd_base_tex']
        output = nodes['Material Output'].inputs['Surface']
        previous = output.links[0].from_socket
        fill = nodes.new('ShaderNodeEmission')
        if i == 10:
            graph.links.new(tex.outputs['Color'], fill.inputs['Color'])
            fill.inputs['Strength'].default_value = 1.65
        else:
            fill.inputs['Color'].default_value = (.82,.76,.78,1)
        alpha = nodes.new('ShaderNodeMath')
        alpha.operation = 'MULTIPLY'
        alpha.inputs[1].default_value = lift
        graph.links.new(tex.outputs['Alpha'], alpha.inputs[0])
        mix = nodes.new('ShaderNodeMixShader')
        graph.links.new(alpha.outputs[0], mix.inputs[0])
        graph.links.new(previous, mix.inputs[1])
        graph.links.new(fill.outputs[0], mix.inputs[2])
        graph.links.new(mix.outputs[0], output)

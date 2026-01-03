"""
ECG质量评估CNN模型
基于论文实现的1D CNN架构
"""

import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers, models


def create_ecg_cnn_model(input_shape=(1800, 1),
                        conv_layers=4,
                        dense_layers=4,
                        kernel_size=(5, 1),
                        activation='elu',
                        dropout_rate=0.3,
                        conv_filters=[8, 16, 32, 64, 128],
                        dense_neurons=[64, 32, 16, 8, 1],
                        pool_size=(3, 1),
                        pool_stride=2):
    """
    创建ECG信号质量评估CNN模型
    
    论文架构：
    - 输入: dECG信号 (1800 samples)
    - 卷积层: 2-5层，每层后接最大池化和Dropout
    - 全连接层: 3-5层
    - 输出: sigmoid激活的二分类
    
    参数:
        input_shape: 输入形状 (样本数, 通道数)
        conv_layers: 卷积层数量 (2-5)
        dense_layers: 全连接层数量 (3-5)
        kernel_size: 卷积核大小
        activation: 激活函数 ('relu', 'leaky_relu', 'elu')
        dropout_rate: Dropout比率
        conv_filters: 每层的卷积核数量列表
        dense_neurons: 每层的神经元数量列表
        pool_size: 池化窗口大小
        pool_stride: 池化步长
    
    返回:
        Keras模型
    """
    # 输入层
    inputs = keras.Input(shape=input_shape, name='input')
    x = inputs
    
    # 添加卷积层
    for i in range(conv_layers):
        num_filters = conv_filters[i] if i < len(conv_filters) else conv_filters[-1]
        
        # 卷积层
        x = layers.Conv1D(
            filters=num_filters,
            kernel_size=kernel_size[0],
            padding='same',
            name=f'conv{i+1}'
        )(x)
        
        # 激活函数
        x = apply_activation(x, activation, name=f'activation{i+1}')
        
        # 最大池化
        x = layers.MaxPooling1D(
            pool_size=pool_size[0],
            strides=pool_stride,
            padding='same',
            name=f'maxpool{i+1}'
        )(x)
        
        # Dropout
        x = layers.Dropout(dropout_rate, name=f'dropout{i+1}')(x)
    
    # Flatten层
    x = layers.Flatten(name='flatten')(x)
    
    # 添加全连接层
    for i in range(dense_layers):
        neurons = dense_neurons[i] if i < len(dense_neurons) else dense_neurons[-1]
        
        # 最后一层使用sigmoid，其他层使用指定激活函数
        if i == dense_layers - 1:
            x = layers.Dense(1, activation='sigmoid', name='output')(x)
        else:
            x = layers.Dense(neurons, name=f'dense{i+1}')(x)
            x = apply_activation(x, activation, name=f'dense_activation{i+1}')
            x = layers.Dropout(dropout_rate, name=f'dense_dropout{i+1}')(x)
    
    # 创建模型
    model = models.Model(inputs=inputs, outputs=x, name='ECG_SQA_CNN')
    
    return model


def apply_activation(x, activation_type, name=None):
    """
    应用激活函数
    
    参数:
        x: 输入张量
        activation_type: 激活函数类型
        name: 层名称
    
    返回:
        激活后的张量
    """
    if activation_type == 'relu':
        return layers.ReLU(name=name)(x)
    elif activation_type == 'leaky_relu':
        return layers.LeakyReLU(alpha=0.01, name=name)(x)
    elif activation_type == 'elu':
        return layers.ELU(name=name)(x)
    else:
        raise ValueError(f"不支持的激活函数: {activation_type}")


def get_optimal_model(input_shape=(1800, 1)):
    """
    获取论文中的最优模型配置
    
    最优配置（基于论文结果）:
    - 激活函数: ELU
    - 卷积核大小: 5x1 或 6x1
    - 卷积层: 4
    - 全连接层: 4
    
    返回:
        Keras模型
    """
    model = create_ecg_cnn_model(
        input_shape=input_shape,
        conv_layers=4,
        dense_layers=4,
        kernel_size=(5, 1),
        activation='elu',
        dropout_rate=0.3,
        conv_filters=[8, 16, 32, 64],
        dense_neurons=[64, 32, 16, 8, 1],
        pool_size=(3, 1),
        pool_stride=2
    )
    
    return model


def compile_model(model, 
                 learning_rate=0.001,
                 optimizer='adam',
                 loss='binary_crossentropy',
                 metrics=['accuracy']):
    """
    编译模型
    
    参数:
        model: Keras模型
        learning_rate: 学习率
        optimizer: 优化器
        loss: 损失函数
        metrics: 评估指标列表
    
    返回:
        编译后的模型
    """
    if optimizer == 'adam':
        opt = keras.optimizers.Adam(learning_rate=learning_rate)
    elif optimizer == 'sgd':
        opt = keras.optimizers.SGD(learning_rate=learning_rate)
    elif optimizer == 'rmsprop':
        opt = keras.optimizers.RMSprop(learning_rate=learning_rate)
    else:
        raise ValueError(f"不支持的优化器: {optimizer}")
    
    model.compile(
        optimizer=opt,
        loss=loss,
        metrics=metrics
    )
    
    return model


def print_model_info(model):
    """
    打印模型信息
    
    参数:
        model: Keras模型
    """
    print("\n" + "="*70)
    print("模型架构信息")
    print("="*70)
    model.summary()
    print("="*70)
    
    # 计算总参数
    total_params = model.count_params()
    print(f"\n总参数数量: {total_params:,}")
    
    # 估算模型大小
    import tempfile
    import os
    import time
    
    # 使用新的.keras格式，并确保文件正确关闭
    with tempfile.NamedTemporaryFile(suffix='.keras', delete=False) as tmp:
        tmp_path = tmp.name
    
    try:
        model.save(tmp_path)
        size_kb = os.path.getsize(tmp_path) / 1024
    finally:
        # Windows需要短暂延迟确保文件完全释放
        time.sleep(0.1)
        try:
            os.remove(tmp_path)
        except PermissionError:
            # 如果仍然无法删除，延迟更长时间再试
            time.sleep(0.5)
            try:
                os.remove(tmp_path)
            except:
                pass  # 忽略清理失败（临时文件会被系统自动清理）
    
    print(f"模型大小: {size_kb:.2f} KB ({size_kb/1024:.2f} MB)")
    print("="*70 + "\n")


# 预定义模型配置
MODEL_CONFIGS = {
    'small': {
        'conv_layers': 2,
        'dense_layers': 3,
        'kernel_size': (3, 1),
        'activation': 'relu'
    },
    'medium': {
        'conv_layers': 3,
        'dense_layers': 3,
        'kernel_size': (4, 1),
        'activation': 'relu'
    },
    'large': {
        'conv_layers': 4,
        'dense_layers': 4,
        'kernel_size': (5, 1),
        'activation': 'elu'
    },
    'optimal': {
        'conv_layers': 4,
        'dense_layers': 4,
        'kernel_size': (5, 1),
        'activation': 'elu'
    }
}


def create_model_from_config(config_name='optimal', input_shape=(1800, 1)):
    """
    根据预定义配置创建模型
    
    参数:
        config_name: 配置名称
        input_shape: 输入形状
    
    返回:
        Keras模型
    """
    if config_name not in MODEL_CONFIGS:
        raise ValueError(f"配置 '{config_name}' 不存在。可选: {list(MODEL_CONFIGS.keys())}")
    
    config = MODEL_CONFIGS[config_name]
    model = create_ecg_cnn_model(input_shape=input_shape, **config)
    
    return model




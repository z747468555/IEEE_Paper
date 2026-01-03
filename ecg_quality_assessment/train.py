"""
ECG质量评估模型训练脚本
"""

import os
import argparse
import yaml
import numpy as np
import tensorflow as tf
from pathlib import Path
from datetime import datetime

from models.ecg_cnn import get_optimal_model, compile_model, print_model_info
from models.model_builder import ModelBuilder
from data_loader import ECGDataLoader, create_demo_dataset
from utils.metrics import calculate_all_metrics, print_metrics


def set_seeds(seed=42):
    """设置随机种子以保证可复现性"""
    np.random.seed(seed)
    tf.random.set_seed(seed)
    os.environ['PYTHONHASHSEED'] = str(seed)


def setup_gpu():
    """配置GPU"""
    gpus = tf.config.list_physical_devices('GPU')
    if gpus:
        try:
            for gpu in gpus:
                tf.config.experimental.set_memory_growth(gpu, True)
            print(f"✓ 找到 {len(gpus)} 个GPU，已启用内存增长")
        except RuntimeError as e:
            print(f"GPU配置错误: {e}")
    else:
        print("⚠ 未检测到GPU，将使用CPU训练")


def load_config(config_path='configs/config.yaml'):
    """加载配置文件"""
    with open(config_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
    return config


def create_callbacks(checkpoint_dir, log_dir, config):
    """
    创建训练回调函数
    
    参数:
        checkpoint_dir: 模型检查点目录
        log_dir: 日志目录
        config: 配置字典
    
    返回:
        回调列表
    """
    callbacks = []
    
    # 模型检查点
    if config['training']['checkpoint']['enabled']:
        checkpoint_path = os.path.join(checkpoint_dir, 'best_model.keras')
        checkpoint_callback = tf.keras.callbacks.ModelCheckpoint(
            filepath=checkpoint_path,
            monitor=config['training']['checkpoint']['monitor'],
            save_best_only=config['training']['checkpoint']['save_best_only'],
            verbose=1
        )
        callbacks.append(checkpoint_callback)
    
    # 早停
    if config['training']['early_stopping']['enabled']:
        early_stop_callback = tf.keras.callbacks.EarlyStopping(
            monitor=config['training']['early_stopping']['monitor'],
            patience=config['training']['early_stopping']['patience'],
            restore_best_weights=True,
            verbose=1
        )
        callbacks.append(early_stop_callback)
    
    # 学习率调度
    if config['training']['lr_scheduler']['enabled']:
        lr_callback = tf.keras.callbacks.ReduceLROnPlateau(
            monitor='val_loss',
            factor=config['training']['lr_scheduler']['factor'],
            patience=config['training']['lr_scheduler']['patience'],
            min_lr=config['training']['lr_scheduler']['min_lr'],
            verbose=1
        )
        callbacks.append(lr_callback)
    
    # TensorBoard
    if config['experiment']['logging']['save_logs']:
        tensorboard_callback = tf.keras.callbacks.TensorBoard(
            log_dir=log_dir,
            histogram_freq=1,
            write_graph=True
        )
        callbacks.append(tensorboard_callback)
    
    return callbacks


def train_model(model, X_train, y_train, X_val, y_val, config, callbacks):
    """
    训练模型
    
    参数:
        model: Keras模型
        X_train, y_train: 训练数据
        X_val, y_val: 验证数据
        config: 配置字典
        callbacks: 回调列表
    
    返回:
        训练历史
    """
    print("\n" + "="*70)
    print("开始训练模型")
    print("="*70)
    
    history = model.fit(
        X_train, y_train,
        batch_size=config['training']['batch_size'],
        epochs=config['training']['epochs'],
        validation_data=(X_val, y_val),
        callbacks=callbacks,
        verbose=1
    )
    
    print("\n" + "="*70)
    print("训练完成!")
    print("="*70 + "\n")
    
    return history


def evaluate_model(model, X_test, y_test, dataset_name="Test"):
    """
    评估模型
    
    参数:
        model: 训练好的模型
        X_test: 测试数据
        y_test: 测试标签
        dataset_name: 数据集名称
    
    返回:
        评估指标字典
    """
    print(f"\n评估模型 - {dataset_name} 数据集")
    
    # 预测
    y_pred_proba = model.predict(X_test, verbose=0)
    y_pred = (y_pred_proba > 0.5).astype(int).flatten()
    
    # 计算指标
    metrics = print_metrics(y_test, y_pred, dataset_name)
    
    return metrics, y_pred, y_pred_proba


def save_results(history, metrics, save_dir):
    """保存训练结果"""
    import matplotlib.pyplot as plt
    
    save_dir = Path(save_dir)
    save_dir.mkdir(parents=True, exist_ok=True)
    
    # 保存训练历史
    history_path = save_dir / 'training_history.npy'
    np.save(history_path, history.history)
    
    # 保存评估指标
    metrics_path = save_dir / 'metrics.yaml'
    with open(metrics_path, 'w', encoding='utf-8') as f:
        yaml.dump(metrics, f)
    
    # 绘制训练曲线
    fig, axes = plt.subplots(2, 2, figsize=(15, 10))
    
    # 损失曲线
    axes[0, 0].plot(history.history['loss'], label='训练损失')
    axes[0, 0].plot(history.history['val_loss'], label='验证损失')
    axes[0, 0].set_title('模型损失')
    axes[0, 0].set_xlabel('Epoch')
    axes[0, 0].set_ylabel('Loss')
    axes[0, 0].legend()
    axes[0, 0].grid(True)
    
    # 准确率曲线
    axes[0, 1].plot(history.history['accuracy'], label='训练准确率')
    axes[0, 1].plot(history.history['val_accuracy'], label='验证准确率')
    axes[0, 1].set_title('模型准确率')
    axes[0, 1].set_xlabel('Epoch')
    axes[0, 1].set_ylabel('Accuracy')
    axes[0, 1].legend()
    axes[0, 1].grid(True)
    
    # 学习率曲线（如果有）
    if 'lr' in history.history:
        axes[1, 0].plot(history.history['lr'])
        axes[1, 0].set_title('学习率')
        axes[1, 0].set_xlabel('Epoch')
        axes[1, 0].set_ylabel('Learning Rate')
        axes[1, 0].grid(True)
    
    # 指标对比
    metrics_names = list(metrics.keys())
    metrics_values = list(metrics.values())
    axes[1, 1].bar(metrics_names, metrics_values)
    axes[1, 1].set_title('测试集性能指标')
    axes[1, 1].set_ylabel('百分比 (%)')
    axes[1, 1].tick_params(axis='x', rotation=45)
    axes[1, 1].grid(True, axis='y')
    
    plt.tight_layout()
    plot_path = save_dir / 'training_curves.png'
    plt.savefig(plot_path, dpi=300, bbox_inches='tight')
    print(f"✓ 训练曲线已保存到: {plot_path}")
    plt.close()


def main(args):
    """主训练流程"""
    
    # 设置随机种子
    set_seeds(args.seed)
    
    # 配置GPU
    if args.use_gpu:
        setup_gpu()
    
    # 加载配置
    config = load_config(args.config)
    
    # 创建结果目录
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    experiment_name = f"{config['experiment']['name']}_{timestamp}"
    results_dir = Path(config['experiment']['results']['save_dir']) / experiment_name
    checkpoint_dir = Path('./checkpoints') / experiment_name
    log_dir = Path(config['experiment']['logging']['log_dir']) / experiment_name
    
    for dir_path in [results_dir, checkpoint_dir, log_dir]:
        dir_path.mkdir(parents=True, exist_ok=True)
    
    print("\n" + "="*70)
    print(f"实验名称: {experiment_name}")
    print(f"结果目录: {results_dir}")
    print("="*70 + "\n")
    
    # 加载或创建数据集
    if args.use_demo_data:
        print("使用演示数据集...")
        (X_train, y_train), (X_test, y_test) = create_demo_dataset(
            n_clean=args.demo_size,
            n_noisy=args.demo_size,
            segment_samples=config['data']['segment_samples']
        )
    elif args.data_path:
        print(f"从文件加载数据集: {args.data_path}")
        data_loader = ECGDataLoader()
        (X_train, y_train), (X_test, y_test) = data_loader.load_dataset(args.data_path)
    else:
        raise ValueError("请指定 --use-demo-data 或 --data-path")
    
    # 打印数据信息
    print(f"训练集形状: X={X_train.shape}, y={y_train.shape}")
    print(f"测试集形状: X={X_test.shape}, y={y_test.shape}")
    print(f"类别分布 - 干净: {np.sum(y_train==0)}, 噪声: {np.sum(y_train==1)}\n")
    
    # 创建验证集（从训练集中分出20%）
    val_split = 0.2
    n_val = int(len(X_train) * val_split)
    indices = np.random.permutation(len(X_train))
    
    X_val = X_train[indices[:n_val]]
    y_val = y_train[indices[:n_val]]
    X_train = X_train[indices[n_val:]]
    y_train = y_train[indices[n_val:]]
    
    print(f"验证集形状: X={X_val.shape}, y={y_val.shape}\n")
    
    # 创建模型
    if args.model_config == 'optimal':
        print("使用最优模型配置...")
        model = get_optimal_model(input_shape=X_train.shape[1:])
    else:
        print(f"使用自定义配置: {args.model_config}")
        builder = ModelBuilder(input_shape=X_train.shape[1:])
        model = builder.create_model_from_config(
            config['model'][args.model_config]
        )
    
    # 编译模型
    model = compile_model(
        model,
        learning_rate=config['training']['learning_rate'],
        optimizer=config['training']['optimizer'],
        loss=config['training']['loss'],
        metrics=config['training']['metrics']
    )
    
    # 打印模型信息
    print_model_info(model)
    
    # 创建回调
    callbacks = create_callbacks(checkpoint_dir, log_dir, config)
    
    # 训练模型
    history = train_model(
        model, X_train, y_train, X_val, y_val,
        config, callbacks
    )
    
    # 评估模型
    metrics_test, y_pred, y_pred_proba = evaluate_model(
        model, X_test, y_test, "测试集"
    )
    
    metrics_train, _, _ = evaluate_model(
        model, X_train, y_train, "训练集"
    )
    
    # 保存结果
    save_results(history, metrics_test, results_dir)
    
    # 保存最终模型（使用新的.keras格式）
    final_model_path = checkpoint_dir / 'final_model.keras'
    model.save(final_model_path)
    print(f"\n✓ 最终模型已保存到: {final_model_path}\n")
    
    print("="*70)
    print("训练流程完成！")
    print(f"结果保存在: {results_dir}")
    print("="*70 + "\n")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='训练ECG质量评估模型')
    
    # 数据参数
    parser.add_argument('--data-path', type=str, default=None,
                       help='数据集文件路径')
    parser.add_argument('--use-demo-data', action='store_true',
                       help='使用演示数据集')
    parser.add_argument('--demo-size', type=int, default=1000,
                       help='演示数据集大小')
    
    # 模型参数
    parser.add_argument('--model-config', type=str, default='optimal',
                       choices=['optimal', 'small', 'medium', 'large'],
                       help='模型配置')
    parser.add_argument('--config', type=str, default='configs/config.yaml',
                       help='配置文件路径')
    
    # 训练参数
    parser.add_argument('--use-gpu', action='store_true', default=True,
                       help='使用GPU训练')
    parser.add_argument('--seed', type=int, default=42,
                       help='随机种子')
    
    args = parser.parse_args()
    
    main(args)




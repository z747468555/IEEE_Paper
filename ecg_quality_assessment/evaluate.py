"""
ECG质量评估模型测试和评估脚本
"""

import argparse
import numpy as np
import tensorflow as tf
from pathlib import Path
import time

from data_loader import ECGDataLoader, create_demo_dataset
from utils.metrics import (
    print_metrics, plot_confusion_matrix, plot_roc_curve,
    generate_classification_report, measure_inference_time,
    calculate_model_size
)


def load_model(model_path):
    """加载训练好的模型"""
    print(f"加载模型: {model_path}")
    model = tf.keras.models.load_model(model_path)
    print("✓ 模型加载成功\n")
    return model


def evaluate_on_dataset(model, X_test, y_test, dataset_name="Test",
                       save_dir=None, show_plots=False):
    """
    在数据集上评估模型
    
    参数:
        model: 模型
        X_test: 测试数据
        y_test: 测试标签
        dataset_name: 数据集名称
        save_dir: 结果保存目录
        show_plots: 是否显示图表
    
    返回:
        评估指标字典
    """
    print(f"\n{'='*70}")
    print(f"评估模型 - {dataset_name}")
    print(f"{'='*70}\n")
    
    # 预测
    print("正在预测...")
    y_pred_proba = model.predict(X_test, verbose=1)
    y_pred = (y_pred_proba > 0.5).astype(int).flatten()
    
    # 计算指标
    metrics = print_metrics(y_test, y_pred, dataset_name)
    
    # 生成分类报告
    if save_dir:
        report_path = Path(save_dir) / f'{dataset_name}_classification_report.txt'
        generate_classification_report(y_test, y_pred, report_path)
    else:
        generate_classification_report(y_test, y_pred)
    
    # 绘制混淆矩阵
    cm_path = Path(save_dir) / f'{dataset_name}_confusion_matrix.png' if save_dir else None
    plot_confusion_matrix(y_test, y_pred, cm_path)
    if not show_plots:
        import matplotlib.pyplot as plt
        plt.close()
    
    # 绘制ROC曲线
    roc_path = Path(save_dir) / f'{dataset_name}_roc_curve.png' if save_dir else None
    roc_auc = plot_roc_curve(y_test, y_pred_proba, roc_path)
    if not show_plots:
        import matplotlib.pyplot as plt
        plt.close()
    
    if roc_auc:
        print(f"ROC AUC: {roc_auc:.4f}\n")
    
    return metrics


def benchmark_model(model, test_sample, num_iterations=100):
    """
    性能基准测试
    
    参数:
        model: 模型
        test_sample: 测试样本
        num_iterations: 迭代次数
    
    返回:
        性能统计信息
    """
    print(f"\n{'='*70}")
    print("模型性能基准测试")
    print(f"{'='*70}\n")
    
    # 模型大小
    model_size = calculate_model_size(model)
    print(f"模型大小: {model_size:.2f} KB ({model_size/1024:.2f} MB)")
    
    # 参数数量
    total_params = model.count_params()
    trainable_params = sum([tf.keras.backend.count_params(w) 
                           for w in model.trainable_weights])
    non_trainable_params = total_params - trainable_params
    
    print(f"总参数: {total_params:,}")
    print(f"可训练参数: {trainable_params:,}")
    print(f"不可训练参数: {non_trainable_params:,}")
    
    # 推理时间
    print(f"\n测量推理时间 ({num_iterations} 次迭代)...")
    mean_time, std_time = measure_inference_time(model, test_sample, num_iterations)
    
    print(f"平均推理时间: {mean_time:.2f} ± {std_time:.2f} ms")
    print(f"吞吐量: {1000/mean_time:.2f} samples/second")
    
    # FLOPs计算（近似）
    try:
        from tensorflow.python.framework.convert_to_constants import convert_variables_to_constants_v2
        
        # 获取具体函数
        full_model = tf.function(lambda x: model(x))
        full_model = full_model.get_concrete_function(
            tf.TensorSpec(model.inputs[0].shape, model.inputs[0].dtype))
        
        # 转换变量为常量
        frozen_func = convert_variables_to_constants_v2(full_model)
        frozen_func.graph.as_graph_def()
        
        # 计算FLOPs
        from tensorflow.python.profiler.model_analyzer import profile
        from tensorflow.python.profiler.option_builder import ProfileOptionBuilder
        
        opts = ProfileOptionBuilder.float_operation()
        flops = profile(frozen_func.graph, options=opts).total_float_ops
        print(f"FLOPs: {flops/1e6:.2f} M")
    except:
        print("FLOPs: 无法计算")
    
    print(f"\n{'='*70}\n")
    
    results = {
        'model_size_kb': model_size,
        'total_params': total_params,
        'inference_time_ms': mean_time,
        'inference_std_ms': std_time,
        'throughput': 1000/mean_time
    }
    
    return results


def test_on_multiple_datasets(model, datasets_dict, save_dir=None):
    """
    在多个数据集上测试模型
    
    参数:
        model: 模型
        datasets_dict: 数据集字典 {'name': (X, y)}
        save_dir: 保存目录
    
    返回:
        所有结果的字典
    """
    all_results = {}
    
    for dataset_name, (X_test, y_test) in datasets_dict.items():
        print(f"\n测试数据集: {dataset_name}")
        print(f"样本数: {len(X_test)}")
        
        metrics = evaluate_on_dataset(
            model, X_test, y_test, dataset_name,
            save_dir=save_dir, show_plots=False
        )
        
        all_results[dataset_name] = metrics
    
    # 打印对比表
    print(f"\n{'='*70}")
    print("多数据集性能对比")
    print(f"{'='*70}")
    print(f"{'数据集':<20} {'准确率(%)':<12} {'灵敏度(%)':<12} {'特异性(%)':<12}")
    print(f"{'-'*70}")
    
    for dataset_name, metrics in all_results.items():
        print(f"{dataset_name:<20} "
              f"{metrics['accuracy']:<12.2f} "
              f"{metrics['sensitivity']:<12.2f} "
              f"{metrics['specificity']:<12.2f}")
    
    print(f"{'='*70}\n")
    
    return all_results


def compare_thresholds(model, X_test, y_test, thresholds=[0.3, 0.4, 0.5, 0.6, 0.7]):
    """
    比较不同分类阈值的性能
    
    参数:
        model: 模型
        X_test: 测试数据
        y_test: 测试标签
        thresholds: 阈值列表
    """
    from utils.metrics import calculate_all_metrics
    
    print(f"\n{'='*70}")
    print("不同阈值性能对比")
    print(f"{'='*70}")
    
    y_pred_proba = model.predict(X_test, verbose=0)
    
    print(f"{'阈值':<10} {'准确率(%)':<12} {'灵敏度(%)':<12} {'特异性(%)':<12}")
    print(f"{'-'*70}")
    
    for threshold in thresholds:
        y_pred = (y_pred_proba > threshold).astype(int).flatten()
        metrics = calculate_all_metrics(y_test, y_pred)
        
        print(f"{threshold:<10.2f} "
              f"{metrics['accuracy']:<12.2f} "
              f"{metrics['sensitivity']:<12.2f} "
              f"{metrics['specificity']:<12.2f}")
    
    print(f"{'='*70}\n")


def main(args):
    """主评估流程"""
    
    # 加载模型
    model = load_model(args.model_path)
    
    # 创建结果目录
    if args.save_dir:
        save_dir = Path(args.save_dir)
        save_dir.mkdir(parents=True, exist_ok=True)
    else:
        save_dir = None
    
    # 加载数据
    if args.use_demo_data:
        print("使用演示数据集...")
        _, (X_test, y_test) = create_demo_dataset(
            n_clean=args.demo_size,
            n_noisy=args.demo_size
        )
        datasets = {'Demo': (X_test, y_test)}
    elif args.data_path:
        print(f"从文件加载数据: {args.data_path}")
        data_loader = ECGDataLoader()
        _, (X_test, y_test) = data_loader.load_dataset(args.data_path)
        datasets = {'Test': (X_test, y_test)}
    else:
        raise ValueError("请指定 --use-demo-data 或 --data-path")
    
    # 评估模型
    if args.benchmark:
        # 性能基准测试
        test_sample = X_test[:1]
        benchmark_results = benchmark_model(
            model, test_sample, args.num_iterations
        )
    
    # 在数据集上评估
    results = test_on_multiple_datasets(model, datasets, save_dir)
    
    # 阈值对比
    if args.compare_thresholds:
        compare_thresholds(model, X_test, y_test)
    
    # 保存结果
    if save_dir:
        import yaml
        results_path = save_dir / 'evaluation_results.yaml'
        
        save_data = {
            'model_path': str(args.model_path),
            'datasets': list(datasets.keys()),
            'results': results
        }
        
        if args.benchmark:
            save_data['benchmark'] = benchmark_results
        
        with open(results_path, 'w', encoding='utf-8') as f:
            yaml.dump(save_data, f)
        
        print(f"✓ 评估结果已保存到: {results_path}\n")
    
    print("="*70)
    print("评估完成！")
    print("="*70 + "\n")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='评估ECG质量评估模型')
    
    # 模型参数
    parser.add_argument('--model-path', type=str, required=True,
                       help='模型文件路径 (.keras 或 .h5)')
    
    # 数据参数
    parser.add_argument('--data-path', type=str, default=None,
                       help='测试数据集文件路径')
    parser.add_argument('--use-demo-data', action='store_true',
                       help='使用演示数据集')
    parser.add_argument('--demo-size', type=int, default=500,
                       help='演示数据集大小')
    
    # 评估选项
    parser.add_argument('--benchmark', action='store_true',
                       help='执行性能基准测试')
    parser.add_argument('--num-iterations', type=int, default=100,
                       help='基准测试迭代次数')
    parser.add_argument('--compare-thresholds', action='store_true',
                       help='比较不同分类阈值')
    
    # 输出参数
    parser.add_argument('--save-dir', type=str, default='./results/evaluation',
                       help='结果保存目录')
    
    args = parser.parse_args()
    
    main(args)




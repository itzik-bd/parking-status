# Machine learning model

## Creating dataset

### Collect data

The images were captured periodically, every 30 minutes, from the same camera that the application uses.

### Label data

Create a directory `mkdir parking-status-dataset`.

Manually label the images into the following folders:
* `available/` - if the parking spot is available
* `taken/` - if no parking spot is available 

After all images were labeled, the directory should look like this (`tree --filelimit=5 parking-status-dataset`): 
```
parking-status-dataset
├── available  [895 entries exceeds filelimit, not opening dir]
└── taken  [776 entries exceeds filelimit, not opening dir]
```
  
### Preparing the dataset
* To minimize the size of the dataset, minimize images to 512x512 pixels (might take a while to finish):
  ```
  find parking-status-dataset -name '*.jpeg' -exec docker run --rm -v $(pwd):/imgs dpokidov/imagemagick /imgs/{} -resize 512x512 /imgs/{} \;
  ```
* Create a tgz file:
  ```
  find parking-status-dataset -name '*.jpeg' -print0 | tar --disable-copyfile -cvzf parking-status-dataset.tgz --files-from -
  ```
* Upload `parking-status-dataset.tgz` to a publicly available URL, and set it as `dataset_url` in the notebook

## Train the model

* Click [here](https://colab.research.google.com/github/itzik-bd/parking-status/blob/main/machine-learning/parking-status-classification.ipynb) to open the Jupyter notebook via Google Colab.
* Run the notebook
* Download the generated model under `/content/model.tflite` to your local machine
* Place it at `model/model.tflite` in the repository root, where the server loads it from

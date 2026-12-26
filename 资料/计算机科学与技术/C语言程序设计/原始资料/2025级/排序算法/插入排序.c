#include<stdio.h>
#define N 6

void insert_sort(int a[]);

void insert_sort(int a[]){
	int i,j,p;
	for(i=1;i<N;i++){
		p=a[i];
		for(j=i-1;j>=0&&p<a[j];j--){
			a[j+1]=a[j];
		}
		a[j+1]=p;
	}
}

int main(){
	int i=0;
	int a[N];
	printf("Please input six number\n");
	for(i=0;i<N;i++){
		scanf("%d",&a[i]);
	}
	insert_sort(a);
	for(i=0;i<N;i++){
		printf("%d\t",a[i]);
	}
	return 0;
}
